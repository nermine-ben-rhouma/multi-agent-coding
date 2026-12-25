import asyncio
import subprocess

from agents.dev_agent.workspace import TARGET, fresh_workspace
from orchestrator.a2a_client import send_task_to_dev, send_verify_to_test
from orchestrator.task_graph import build_feedback
from shared.contracts import Status, TaskRequest, VerifyRequest

BRANCH = "agent/201-health-sale"
GIT = ["git", "-c", "user.name=agent-dev", "-c", "user.email=agent-dev@localhost"]

HEALTH_ROUTE = '''@app.get("/health")
def health():
    return {"status": "ok"}
'''

HEALTH_TEST = '''from fastapi.testclient import TestClient

from app import main

client = TestClient(main.app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
'''


def git(*args: str) -> None:
    subprocess.run(
        [*GIT, *args],
        check=True,
        cwd=TARGET,
        stdin=subprocess.DEVNULL,
        capture_output=True,
    )


def plant_defective_branch() -> None:
    fresh_workspace()
    git("checkout", "-b", BRANCH)
    main_path = TARGET / "demo_repo" / "app" / "main.py"
    source = main_path.read_text(encoding="utf-8").rstrip()
    main_path.write_text(
        "import os\n" + source + "\n\n\n" + HEALTH_ROUTE, encoding="utf-8", newline="\n"
    )
    test_path = TARGET / "demo_repo" / "tests" / "test_health.py"
    test_path.write_text(HEALTH_TEST, encoding="utf-8", newline="\n")
    git("add", "-A")
    git("commit", "--no-verify", "-m", "Add health endpoint (with deliberate lint defect)")


def show(label: str, status: Status, summary: str, details: list[str]) -> None:
    print(f"{label} : {status.value} - {summary}")
    for line in details:
        print(f"   - {line}")


plant_defective_branch()
print(f"1) Branche piégée créée : {BRANCH}")

verify = VerifyRequest(issue_number=201, branch=BRANCH)
first = asyncio.run(send_verify_to_test(verify))
show(
    "2) Agent Test (avant correction)",
    first.status,
    first.summary,
    [f"{f.test_name} : {f.message}" for f in first.failures],
)
if first.status == Status.SUCCESS:
    print("Le défaut n'a pas été détecté : arrêt.")
    raise SystemExit(1)

task = TaskRequest(
    issue_number=201,
    repo="demo/demo_repo",
    title="Ajouter un endpoint /health",
    objective='Ajouter GET /health qui renvoie {"status": "ok"}.',
    acceptance_criteria=['GET /health renvoie 200 et {"status": "ok"}.'],
    branch=BRANCH,
    previous_feedback=build_feedback(first),
)
dev = asyncio.run(send_task_to_dev(task))
show("3) Agent Dev (reprise)", dev.status, dev.summary, [])

second = asyncio.run(send_verify_to_test(verify))
show(
    "4) Agent Test (après correction)",
    second.status,
    second.summary,
    [f"{f.test_name} : {f.message}" for f in second.failures],
)