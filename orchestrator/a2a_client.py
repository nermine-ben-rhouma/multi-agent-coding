from uuid import uuid4

import httpx
from a2a.client import A2ACardResolver, A2AClient
from a2a.types import MessageSendParams, SendMessageRequest

from shared.contracts import CodeChangeResult, TaskRequest

DEV_AGENT_URL = "http://127.0.0.1:9001"


async def send_task_to_dev(
    task: TaskRequest, base_url: str = DEV_AGENT_URL
) -> CodeChangeResult:
    async with httpx.AsyncClient(timeout=600) as http:
        card = await A2ACardResolver(httpx_client=http, base_url=base_url).get_agent_card()
        client = A2AClient(httpx_client=http, agent_card=card)
        request = SendMessageRequest(
            id=str(uuid4()),
            params=MessageSendParams(
                message={
                    "role": "user",
                    "parts": [{"kind": "text", "text": task.model_dump_json()}],
                    "messageId": uuid4().hex,
                }
            ),
        )
        response = await client.send_message(request)

    data = response.model_dump(mode="json", exclude_none=True)
    if "result" not in data:
        raise RuntimeError(f"Réponse A2A inattendue : {data}")
    text = data["result"]["parts"][0]["text"]
    return CodeChangeResult.model_validate_json(text)