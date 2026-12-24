import asyncio

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.utils import new_agent_text_message
from pydantic import ValidationError

from agents.test_agent.verify import verify_branch
from shared.contracts import Status, TestRunReport, VerifyRequest

# Une seule vérification à la fois : elles partagent le même dossier de travail
_LOCK = asyncio.Lock()


class TestAgentExecutor(AgentExecutor):
    """Reçoit un VerifyRequest, vérifie la branche, renvoie un TestRunReport."""

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        raw = context.get_user_input()
        try:
            request = VerifyRequest.model_validate_json(raw)
        except ValidationError as exc:
            report = TestRunReport(
                status=Status.FAILED,
                summary=f"Requête invalide : {len(exc.errors())} erreur(s) de format.",
            )
        else:
            async with _LOCK:
                try:
                    report = await asyncio.to_thread(verify_branch, request)
                except ValueError as exc:
                    report = TestRunReport(status=Status.FAILED, summary=str(exc))
                except Exception as exc:  # noqa: BLE001
                    report = TestRunReport(
                        status=Status.FAILED,
                        summary=f"Erreur interne de l'agent Test ({type(exc).__name__}).",
                    )
        await event_queue.enqueue_event(new_agent_text_message(report.model_dump_json()))

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise NotImplementedError("Annulation non supportée")