import asyncio
import tempfile
from pathlib import Path
from unittest.mock import MagicMock

from PIL import Image
from nemo_gym.server_utils import ServerClient
from resources_servers.image_tools.app import (
    ImageToolsPivotResourcesServer,
    ImageToolsPivotResourcesServerConfig,
    ImageToolsPivotVerifyRequest,
)
from resources_servers.image_tools.base import execute_image_tool

server = ImageToolsPivotResourcesServer(
    config=ImageToolsPivotResourcesServerConfig(host="127.0.0.1", port=0, entrypoint="app.py"),
    server_client=MagicMock(spec=ServerClient),
)


def tool_call(name, args):
    params = "".join(f"<parameter={key}>{value}</parameter>" for key, value in args.items())
    return f"<tool_call><function={name}>{params}</function></tool_call>"


async def check(name, expected, args, paths, work):
    request = ImageToolsPivotVerifyRequest.model_validate({
        "responses_create_params": {"input": []},
        "response": {
            "id": "r", "created_at": 0, "model": "m", "object": "response",
            "parallel_tool_calls": False, "tool_choice": "auto", "tools": [],
            "output": [{"id": "m", "type": "message", "role": "assistant", "status": "completed",
                        "content": [{"type": "output_text", "text": tool_call(name, args), "annotations": []}]}],
        },
        "expected_action": {"name": name, "arguments": expected},
    })
    scored = await server.verify(request)
    actual = execute_image_tool(name, args, paths, work)["result"]
    measured = actual["match_fraction"] if name == "find_color_tool" else actual["count"]
    print(f"{name}: args={args}, reward={scored.reward}, score={scored.argument_score}, "
          f"{('matched_fraction' if name == 'find_color_tool' else 'count')}={measured}")


async def main():
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        image = Image.new("RGB", (200, 100), (220, 40, 40))
        image.paste((60, 160, 220), (0, 0, 100, 100))
        image.save(work / "test.png")
        paths = [str(work / "test.png")]
        find_expected = {"color": [60, 160, 220], "tolerance": 60, "img_idx": 0}
        for args in [
            find_expected,
            {"color": [60, 160, 220], "tolerance": 255, "img_idx": 0},
            {"color": [128, 128, 128], "tolerance": 60, "img_idx": 0},
        ]:
            await check("find_color_tool", find_expected, args, paths, work)
        count_expected = {"tolerance": 40, "min_size": 100, "img_idx": 0}
        for args in [
            count_expected,
            {"tolerance": 255, "min_size": 999999, "img_idx": 0},
        ]:
            await check("count_objects_tool", count_expected, args, paths, work)


asyncio.run(main())
