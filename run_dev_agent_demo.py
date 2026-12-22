import asyncio

from agents.dev_agent.brain import run_dev_agent
from agents.dev_agent.workspace import fresh_workspace
from shared.contracts import TaskRequest

fresh_workspace()

task = TaskRequest(
    issue_number=15,
    repo="nermine-ben-rhouma/multi-agent-coding",
    title="Ajouter un endpoint /health",
    objective='Ajouter GET /health qui renvoie {"status": "ok"}.',
    acceptance_criteria=[
        'GET /health renvoie le code 200 et {"status": "ok"}.',
        "Un test vérifie cet endpoint.",
    ],
)

result = asyncio.run(run_dev_agent(task))
print(result.model_dump_json(indent=2))