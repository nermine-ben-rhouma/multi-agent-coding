import asyncio

from orchestrator.a2a_client import send_task_to_dev
from shared.contracts import TaskRequest

task = TaskRequest(
    issue_number=15,
    repo="nermine-ben-rhouma/multi-agent-coding",
    title="Ajouter un endpoint /health",
    objective="Ajouter GET /health qui renvoie {\"status\": \"ok\"}.",
    acceptance_criteria=["Le test de l'endpoint /health renvoie 200."],
)

result = asyncio.run(send_task_to_dev(task))
print(result.model_dump_json(indent=2))