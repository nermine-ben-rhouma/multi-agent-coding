import uvicorn
from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCapabilities, AgentCard, AgentSkill

from agents.test_agent.executor import TestAgentExecutor

HOST = "127.0.0.1"
PORT = 9002

skill = AgentSkill(
    id="verify_branch",
    name="Vérifier une branche",
    description="Reçoit un VerifyRequest (JSON), lance tests et linter dans le sandbox "
    "et renvoie un TestRunReport (JSON).",
    tags=["tests", "lint", "python"],
    examples=[],
)

card = AgentCard(
    name="Agent Test",
    description="Agent qui vérifie indépendamment le travail de l'agent Dev.",
    url=f"http://{HOST}:{PORT}/",
    version="0.1.0",
    default_input_modes=["text"],
    default_output_modes=["text"],
    capabilities=AgentCapabilities(streaming=False),
    skills=[skill],
)

handler = DefaultRequestHandler(
    agent_executor=TestAgentExecutor(),
    task_store=InMemoryTaskStore(),
)

app = A2AStarletteApplication(agent_card=card, http_handler=handler).build()

if __name__ == "__main__":
    uvicorn.run(app, host=HOST, port=PORT)