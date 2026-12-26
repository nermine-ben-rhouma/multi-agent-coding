import os

from dotenv import load_dotenv

load_dotenv()


def get_llm(
    temperature: float = 0,
    session_id: str | None = None,
    trace_name: str = "llm",
):
    provider = os.getenv("LLM_PROVIDER", "groq")
    model = os.getenv("LLM_MODEL")

    callbacks = []
    if session_id:
        from shared.tracing import get_handler

        handler = get_handler(session_id, trace_name)
        if handler is not None:
            callbacks.append(handler)

    if provider == "groq":
        from langchain_groq import ChatGroq

        return ChatGroq(
            model=model,
            temperature=temperature,
            timeout=60,
            max_retries=1,
            callbacks=callbacks,
        )

    raise ValueError(f"Fournisseur inconnu : {provider}")