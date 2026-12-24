import asyncio

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.utils import new_agent_text_message
from pydantic import ValidationError

from agents.dev_agent.brain import run_dev_agent
from agents.dev_agent.workspace import fresh_workspace
from shared.contracts import CodeChangeResult, Status, TaskRequest

# Une seule tâche à la fois : toutes partagent le même espace de travail
_WORKSPACE_LOCK = asyncio.Lock()


class DevAgentExecutor(AgentExecutor):
    """Reçoit un TaskRequest, travaille dans le sandbox, renvoie un CodeChangeResult."""

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        raw = context.get_user_input()
        try:
            task = TaskRequest.model_validate_json(raw)
        except ValidationError as exc:
            result = CodeChangeResult(
                status=Status.FAILED,
                branch="",
                summary=f"Requête invalide : {len(exc.errors())} erreur(s) de format.",
            )
        else:
            # Reprise après un échec de test : on garde la branche existante
            continuing = bool(task.branch and task.previous_feedback)
            async with _WORKSPACE_LOCK:
                try:
                    if not continuing:
                        await asyncio.to_thread(fresh_workspace)
                    result = await run_dev_agent(task)
                except Exception as exc:  # noqa: BLE001
                    result = CodeChangeResult(
                        status=Status.FAILED,
                        branch="",
                        summary=f"Erreur interne de l'agent Dev ({type(exc).__name__}).",
                    )
        await event_queue.enqueue_event(new_agent_text_message(result.model_dump_json()))

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise NotImplementedError("Annulation non supportée")