import asyncio

import httpx
from a2a.client.errors import A2AClientHTTPError

from orchestrator.a2a_client import send_verify_to_test
from orchestrator.publish import PublishError, publish_result
from shared.contracts import CodeChangeResult, Status, VerifyRequest

BRANCH = "agent/201-health-sale"
ISSUE_NUMBER = 15

try:
    report = asyncio.run(
        send_verify_to_test(VerifyRequest(issue_number=ISSUE_NUMBER, branch=BRANCH))
    )
except (A2AClientHTTPError, httpx.HTTPError) as exc:
    raise SystemExit(
        "Agent Test injoignable : lance d'abord python -m agents.test_agent.server "
        f"({type(exc).__name__})."
    ) from exc
print("Agent Test :", report.status.value, "-", report.summary)

dev = CodeChangeResult(
    status=Status.SUCCESS,
    branch=BRANCH,
    summary="Ajout de GET /health (démonstration de publication).",
)
try:
    url = publish_result(ISSUE_NUMBER, "Ajouter un endpoint /health", dev, report)
except PublishError as exc:
    raise SystemExit(f"Publication impossible : {exc}") from exc
print("Pull request :", url)