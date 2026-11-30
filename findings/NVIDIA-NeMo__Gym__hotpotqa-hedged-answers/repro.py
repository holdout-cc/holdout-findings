import asyncio
import json
from unittest.mock import MagicMock

from nemo_gym.openai_utils import NeMoGymResponse
from nemo_gym.server_utils import ServerClient
from resources_servers.hotpotqa_qa.app import (
    HotpotQAQAResourcesServer,
    HotpotQAQAResourcesServerConfig,
    HotpotQAQAVerifyRequest,
)

server = HotpotQAQAResourcesServer(
    config=HotpotQAQAResourcesServerConfig(host="", port=0, entrypoint="", name=""),
    server_client=MagicMock(spec=ServerClient),
)


async def check(gold, answer):
    response = NeMoGymResponse.model_validate({
        "id": "r", "created_at": 0, "model": "m", "object": "response",
        "parallel_tool_calls": False, "tool_choice": "auto", "tools": [],
        "output": [{"id": "m", "type": "message", "role": "assistant", "status": "completed",
                    "content": [{"type": "output_text", "text": json.dumps({"answer": answer}), "annotations": []}]}],
    })
    request = HotpotQAQAVerifyRequest(
        responses_create_params={"input": []}, response=response, expected_answer=gold
    )
    result = await server.verify(request)
    print(f"gold={gold!r}, answer={answer!r}, reward={result.reward}, EM={result.answer_em}")


async def main():
    for gold, answer in [
        ("blue", "blue"),
        ("blue", "red"),
        ("blue", "blue or red"),
        ("blue", "blue is wrong; red is correct"),
        ("yes", "yes"),
        ("yes", "no"),
        ("yes", "yes or no"),
    ]:
        await check(gold, answer)


asyncio.run(main())
