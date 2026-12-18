from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.utils import new_agent_text_message
from pydantic import ValidationError

from shared.contracts import CodeChangeResult, Status, TaskRequest


class DevAgentExecutor(AgentExecutor):
    """Squelette : valide le contrat d'entrée, ne modifie encore aucun code."""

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
            result = CodeChangeResult(
                status=Status.SUCCESS,
                branch="",
                summary=(
                    f"Tâche reçue pour l'issue #{task.issue_number}. "
                    "Agent en construction : aucune modification effectuée."
                ),
            )
        await event_queue.enqueue_event(new_agent_text_message(result.model_dump_json()))

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise NotImplementedError("Annulation non supportée")