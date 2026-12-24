from uuid import uuid4

import httpx
from a2a.client import A2ACardResolver, A2AClient
from a2a.types import MessageSendParams, SendMessageRequest

from shared.contracts import (
    CodeChangeResult,
    TaskRequest,
    TestRunReport,
    VerifyRequest,
)

DEV_AGENT_URL = "http://127.0.0.1:9001"
TEST_AGENT_URL = "http://127.0.0.1:9002"


async def _send(base_url: str, text: str) -> str:
    async with httpx.AsyncClient(timeout=600) as http:
        card = await A2ACardResolver(httpx_client=http, base_url=base_url).get_agent_card()
        client = A2AClient(httpx_client=http, agent_card=card)
        request = SendMessageRequest(
            id=str(uuid4()),
            params=MessageSendParams(
                message={
                    "role": "user",
                    "parts": [{"kind": "text", "text": text}],
                    "messageId": uuid4().hex,
                }
            ),
        )
        response = await client.send_message(request)

    data = response.model_dump(mode="json", exclude_none=True)
    if "result" not in data:
        raise RuntimeError(f"Réponse A2A inattendue : {data}")
    return data["result"]["parts"][0]["text"]


async def send_task_to_dev(
    task: TaskRequest, base_url: str = DEV_AGENT_URL
) -> CodeChangeResult:
    return CodeChangeResult.model_validate_json(await _send(base_url, task.model_dump_json()))


async def send_verify_to_test(
    request: VerifyRequest, base_url: str = TEST_AGENT_URL
) -> TestRunReport:
    return TestRunReport.model_validate_json(await _send(base_url, request.model_dump_json()))