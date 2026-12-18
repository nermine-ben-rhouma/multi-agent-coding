import uvicorn
from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCapabilities, AgentCard, AgentSkill

from agents.dev_agent.executor import DevAgentExecutor

HOST = "127.0.0.1"
PORT = 9001

skill = AgentSkill(
    id="implement_task",
    name="Implémenter une tâche",
    description="Reçoit un TaskRequest (JSON) et renvoie un CodeChangeResult (JSON).",
    tags=["code", "python"],
    examples=[],
)

card = AgentCard(
    name="Agent Dev",
    description="Agent qui modifie le code d'un dépôt pour réaliser une tâche.",
    url=f"http://{HOST}:{PORT}/",
    version="0.1.0",
    default_input_modes=["text"],
    default_output_modes=["text"],
    capabilities=AgentCapabilities(streaming=False),
    skills=[skill],
)

handler = DefaultRequestHandler(
    agent_executor=DevAgentExecutor(),
    task_store=InMemoryTaskStore(),
)

app = A2AStarletteApplication(agent_card=card, http_handler=handler).build()

if __name__ == "__main__":
    uvicorn.run(app, host=HOST, port=PORT)