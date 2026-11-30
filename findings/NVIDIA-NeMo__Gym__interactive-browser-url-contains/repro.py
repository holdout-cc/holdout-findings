# repro.py -- run from the repo root: python repro.py
import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

from nemo_gym.server_utils import SESSION_ID_KEY, ServerClient
from resources_servers.interactive_browser.app import (
    BrowserSeedSessionRequest, BrowserVerifyRequest, ElementRequest, FinishRequest,
    InteractiveBrowserConfig, InteractiveBrowserResourcesServer, NavigateRequest,
)

ROW = json.loads(Path("resources_servers/interactive_browser/data/example.jsonl").read_text().splitlines()[0])
RESPONSE = {"id": "r", "created_at": 0, "model": "m", "object": "response", "output": [],
            "parallel_tool_calls": False, "tool_choice": "auto", "tools": []}

async def episode(act):
    server = InteractiveBrowserResourcesServer(
        config=InteractiveBrowserConfig(name="ib", host="127.0.0.1", port=0, entrypoint="app.py"),
        server_client=MagicMock(spec=ServerClient),
    )
    req = SimpleNamespace(session={SESSION_ID_KEY: "s"})
    await server._open_session("s", BrowserSeedSessionRequest.model_validate(ROW))  # opens site/index.html
    await act(server, req)
    await server.browser_finish(req, FinishRequest(answer=""))
    url = server._session_id_to_state["s"].finished_url.split("/interactive_browser/")[-1]
    body = BrowserVerifyRequest.model_validate({**ROW, "response": RESPONSE})
    return (await server.verify(req, body)).reward, url

async def click_about(server, req):
    obs = (await server.browser_observe(req)).observation
    about = next(line for line in obs.splitlines() if "About" in line).strip()
    await server.browser_click(req, ElementRequest(element_id=int(about[1 : about.index("]")])))

async def do_nothing(server, req):
    pass

def go(url):
    async def act(server, req):
        await server.browser_navigate(req, NavigateRequest(url=url))
    return act

async def main():
    print("task:", ROW["responses_create_params"]["input"][-1]["content"], "| spec:", ROW["verifier_metadata"])
    for name, act in [
        ("click the About link", click_about),
        ("finish on the home page", do_nothing),
        ("navigate to data:text/html,about.html", go("data:text/html,about.html")),
        ("navigate to index.html#about.html", go((Path("resources_servers/interactive_browser/site/index.html").resolve().as_uri()) + "#about.html")),
    ]:
        reward, url = await episode(act)
        print(f"{name:40s} reward={reward}  finished at {url}")

asyncio.run(main())
