# terminal_bench_2_1: a reward.txt planted by the agent is scored as a pass when test.sh times out

- Issue: [NVIDIA-NeMo/Gym#5164](https://github.com/NVIDIA-NeMo/Gym/issues/5164)
- Commit: [`85b42ba`](https://github.com/NVIDIA-NeMo/Gym/tree/85b42ba76a1f16631b91e2e16a0fd7459414c3fc) (`85b42ba76a1f16631b91e2e16a0fd7459414c3fc`)
- Environment: terminal_bench_2_1
- Pattern: planted reward file
- Severity: not yet rated
- Status (as of 2026-12-02): open; fix PR [#5165](https://github.com/NVIDIA-NeMo/Gym/pull/5165) (ours, open)

## Summary

`terminal_bench_2_1` runs `bash /tests/test.sh` in the sandbox the agent used and then reads `/logs/verifier/reward.txt`. Before the tests it only runs `mkdir -p /logs/verifier`, so a file the agent left there stays, and it reads the reward whenever the exec returns a result, without checking `error_type`, which is how the Docker provider and most others report a timeout. If the agent writes `1` to that file and then makes `test.sh` run past `evaluation_timeout`, the planted file is returned as `reward=1.0` with `evaluation_completed=True`. On `regex-log`, a planted file plus a regex that backtracks without end, and a planted file plus an apt `Pre-Invoke` hook that stalls `apt-get update`, both score 1.0, while a wrong regex, a planted file whose tests run and fail, and a hanging regex with nothing planted all score 0.0. In `harbor-framework/terminal-bench-2-1` at `7131e437`, all 89 `test.sh` scripts write `reward.txt` after their test command, none of the 89 task Dockerfiles sets a `USER`, and 82 of the scripts start with `apt-get update`. The repro uses the shipped Docker provider config, the real `regex-log` image and tests and the real `seed_session` and `verify` path; the agent is replaced by fixed shell commands sent through the sandbox `exec`, and `evaluation_timeout` is 240 s instead of 1800.

## Files

- `repro.py`: the reproduction script, exactly as posted in the issue.
- `output.txt`: the output, as posted in the issue, which trimmed it (Ubuntu 24.04, Docker 29.1.3, Python 3.13.14, at `85b42ba`).

## Run

From the repository root, with a running Docker daemon, `uv sync --extra dev --extra sandbox` and a checkout of `harbor-framework/terminal-bench-2-1` at `7131e437`, save `repro.py` and run `.venv/bin/python repro.py <terminal-bench-2-1>/tasks/regex-log 240`. The issue has the full context, the code links and the suggested fixes.
