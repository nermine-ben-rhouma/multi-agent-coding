import base64  # noqa: F401  (réservé : authentification manuelle si besoin)
import contextlib
import json
import os
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

import httpx
from dotenv import load_dotenv
from langchain_core.callbacks import BaseCallbackHandler

load_dotenv()

LOG_FILE = Path(__file__).resolve().parents[1] / "logs" / "traces.jsonl"
MAX_TEXT = 4000
HTTP_OK = (200, 201, 207)

_HANDLERS: dict = {}


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _clip(value) -> str:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    return text[:MAX_TEXT]


def _message_to_dict(message) -> dict:
    data = {"role": getattr(message, "type", "message"), "content": _clip(message.content)}
    calls = getattr(message, "tool_calls", None)
    if calls:
        data["tool_calls"] = [{"name": c.get("name"), "args": _clip(c.get("args"))} for c in calls]
    return data


def _send_to_langfuse(events: list[dict]) -> str:
    """Envoie les événements à l'API d'ingestion de Langfuse. Renvoie "ok" ou la raison."""
    public = os.getenv("LANGFUSE_PUBLIC_KEY")
    secret = os.getenv("LANGFUSE_SECRET_KEY")
    if not (public and secret):
        return "non configuré"
    host = os.getenv("LANGFUSE_HOST", "http://localhost:3000").rstrip("/")
    try:
        response = httpx.post(
            f"{host}/api/public/ingestion",
            json={"batch": events},
            auth=(public, secret),
            timeout=5,
        )
    except httpx.HTTPError as exc:
        return f"injoignable ({type(exc).__name__})"
    if response.status_code not in HTTP_OK:
        return f"HTTP {response.status_code}"
    if response.status_code == 207:
        errors = response.json().get("errors")
        if errors:
            return f"rejeté : {errors}"[:200]
    return "ok"


def _write_log(record: dict) -> None:
    LOG_FILE.parent.mkdir(exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


class TraceHandler(BaseCallbackHandler):
    """Envoie chaque appel au modèle à Langfuse (trace = issue) et au journal local."""

    def __init__(self, trace_id: str, name: str):
        self.trace_id = trace_id
        self.name = name
        self._starts: dict = {}

    def on_chat_model_start(self, serialized, messages, *, run_id, **kwargs):
        params = kwargs.get("invocation_params") or {}
        self._starts[run_id] = (
            time.time(),
            _now(),
            [_message_to_dict(m) for m in messages[0]],
            params,
        )

    def on_llm_start(self, serialized, prompts, *, run_id, **kwargs):
        params = kwargs.get("invocation_params") or {}
        self._starts[run_id] = (
            time.time(),
            _now(),
            [{"role": "user", "content": _clip(p)} for p in prompts],
            params,
        )

    def on_llm_end(self, response, *, run_id, **kwargs):
        with contextlib.suppress(Exception):
            self._finish(run_id, response, None)

    def on_llm_error(self, error, *, run_id, **kwargs):
        with contextlib.suppress(Exception):
            self._finish(run_id, None, error)

    def _finish(self, run_id, response, error) -> None:
        started = self._starts.pop(run_id, None)
        if started is None:
            return
        began, start_iso, inputs, params = started
        model = params.get("model") or params.get("model_name") or os.getenv("LLM_MODEL")
        output, usage = None, None
        if response is not None:
            generation = response.generations[0][0]
            message = getattr(generation, "message", None)
            output = _message_to_dict(message) if message is not None else _clip(generation.text)
            meta = getattr(message, "usage_metadata", None)
            if meta:
                usage = {
                    "input": meta.get("input_tokens", 0),
                    "output": meta.get("output_tokens", 0),
                    "total": meta.get("total_tokens", 0),
                    "unit": "TOKENS",
                }

        body = {
            "id": str(run_id),
            "traceId": self.trace_id,
            "name": self.name,
            "startTime": start_iso,
            "endTime": _now(),
            "model": model,
            "input": inputs,
            "output": output,
            "level": "ERROR" if error else "DEFAULT",
        }
        if error:
            body["statusMessage"] = _clip(str(error))[:300]
        if usage:
            body["usage"] = usage

        events = [
            {
                "id": str(uuid.uuid4()),
                "type": "trace-create",
                "timestamp": start_iso,
                "body": {
                    "id": self.trace_id,
                    "name": self.trace_id,
                    "sessionId": self.trace_id,
                    "tags": ["multi-agent-coding"],
                },
            },
            {
                "id": str(uuid.uuid4()),
                "type": "generation-create",
                "timestamp": start_iso,
                "body": body,
            },
        ]
        status = _send_to_langfuse(events)
        _write_log(
            {
                "timestamp": start_iso,
                "trace_id": self.trace_id,
                "name": self.name,
                "model": model,
                "duration_ms": int((time.time() - began) * 1000),
                "input_tokens": (usage or {}).get("input"),
                "output_tokens": (usage or {}).get("output"),
                "status": "error" if error else "ok",
                "langfuse": status,
            }
        )


def get_handler(session_id: str, trace_name: str) -> TraceHandler:
    """session_id = identifiant de la trace (par exemple issue-34), trace_name = étape."""
    key = (session_id, trace_name)
    if key not in _HANDLERS:
        _HANDLERS[key] = TraceHandler(session_id, trace_name)
    return _HANDLERS[key]


def flush_traces() -> None:
    """Conservé pour compatibilité : les envois sont synchrones."""