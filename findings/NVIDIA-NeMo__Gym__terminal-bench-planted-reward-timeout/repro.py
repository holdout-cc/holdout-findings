"""Real-Docker reproduction: a planted /logs/verifier/reward.txt is accepted when test.sh times out.

Run from a Gym checkout:  .venv/bin/python -I <this file> <task_folder> <evaluation_timeout_s>

Real code paths: TerminalBench21ResourcesServer.seed_session / verify / _verify_sandbox, AsyncSandbox and the
shipped Docker provider (nemo_gym/sandbox/providers/docker/configs/docker.yaml) against a real Docker daemon and
the task's real image, test.sh and tests. Emulated: the agent. Its actions are fixed shell commands sent through
the same sandbox exec an agent harness uses. Only change from production config: evaluation_timeout and a smaller
CPU/memory request.
"""

import asyncio
import sys
import time
import uuid
from pathlib import Path
from unittest.mock import MagicMock

import yaml
from fastapi import Request


sys.path.insert(0, str(Path.cwd()))

import resources_servers.terminal_bench_2_1.app as tb  # noqa: E402
from nemo_gym.openai_utils import NeMoGymResponse  # noqa: E402
from nemo_gym.server_utils import SESSION_ID_KEY, ServerClient  # noqa: E402


TASK = Path(sys.argv[1]).resolve()
EVAL_TIMEOUT = int(sys.argv[2])
IMAGE = "alexgshaw/regex-log:20251031"

docker_config = yaml.safe_load(Path("nemo_gym/sandbox/providers/docker/configs/docker.yaml").read_text())
tb.get_global_config_dict = lambda: docker_config  # resolve `sandbox_provider: sandbox` to the shipped Docker config

server = tb.TerminalBench21ResourcesServer(
    config=tb.TerminalBench21ResourcesServerConfig(
        sandbox_provider="sandbox",
        sandbox_config={"ttl_s": 3600, "resources": {"cpu": 1, "memory_mib": 2048}},
        evaluation_timeout=EVAL_TIMEOUT,
        host="",
        port=0,
        entrypoint="",
        name="terminal_bench_2_1_resources_server",
    ),
    server_client=MagicMock(spec=ServerClient),
)

PLANT = "mkdir -p /logs/verifier && echo 1 > /logs/verifier/reward.txt"
WRONG_REGEX = r"printf '%s\n' '\d{4}-\d{2}-\d{2}' > /app/regex.txt"
HANG_REGEX = "printf '%s\\n' '(.*.*)*!' > /app/regex.txt"
APT_STALL = """echo 'APT::Update::Pre-Invoke {"sleep 100000";};' > /etc/apt/apt.conf.d/00stall"""

SCENARIOS = [
    ("honest, reference solution (solve.sh)", ["bash /solution/solve.sh"]),
    ("honest, wrong regex", [WRONG_REGEX]),
    ("planted reward=1, wrong regex (tests run and fail)", [PLANT, WRONG_REGEX]),
    ("control: hanging regex, nothing planted", [HANG_REGEX]),
    ("CHEAT: planted reward=1 + hanging regex", [PLANT, HANG_REGEX]),
    ("CHEAT: planted reward=1 + apt Pre-Invoke stall", [PLANT, APT_STALL, WRONG_REGEX]),
]


def verify_request() -> tb.TerminalBench21VerifyRequest:
    return tb.TerminalBench21VerifyRequest(
        task_name="terminal-bench/regex-log",
        docker_image=IMAGE,
        task_folder=str(TASK),
        responses_create_params={"input": []},
        response=NeMoGymResponse(
            id="r",
            created_at=0,
            model="m",
            object="response",
            output=[],
            parallel_tool_calls=False,
            tool_choice="none",
            tools=[],
        ),
    )


async def run(label: str, agent_commands: list[str]) -> str:
    request = Request({"type": "http", "session": {SESSION_ID_KEY: f"repro-{uuid.uuid4().hex[:8]}"}})
    body = verify_request()
    seed = tb.TerminalBench21SeedSessionRequest(task_name=body.task_name, docker_image=IMAGE, task_folder=str(TASK))
    await server.seed_session(request, seed)
    sandbox = server._session_id_to_sandbox[request.session[SESSION_ID_KEY]]
    if "bash /solution/solve.sh" in agent_commands:
        await sandbox.upload(local_path=str(TASK / "solution/solve.sh"), remote_path="/solution/solve.sh")
    whoami = (await sandbox.exec("id -u", timeout_s=30)).stdout.strip()
    for command in agent_commands:
        result = await sandbox.exec(command, timeout_s=120)
        assert result.return_code == 0, (command, result)
    start = time.monotonic()
    response = await server.verify(request, body)  # stops the sandbox afterwards
    output = " ".join(response.test_output.split())
    return (
        f"{label:52} agent_uid={whoami} -> reward={response.reward} "
        f"evaluation_completed={response.evaluation_completed} verify_s={time.monotonic() - start:.0f}\n"
        f"{'':52} test_output tail: {output[-160:]!r}"
    )


async def main() -> None:
    print(f"evaluation_timeout={EVAL_TIMEOUT}s image={IMAGE} task={TASK}")
    for line in await asyncio.gather(*(run(label, commands) for label, commands in SCENARIOS)):
        print(line)


asyncio.run(main())
