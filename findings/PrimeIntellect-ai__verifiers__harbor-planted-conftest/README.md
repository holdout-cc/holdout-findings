# Harbor shared grading keeps files left in /tests, so a planted conftest.py makes a wrong answer pass

- Issue: [PrimeIntellect-ai/verifiers#3199](https://github.com/PrimeIntellect-ai/verifiers/issues/3199)
- Commit: [`16cc409`](https://github.com/PrimeIntellect-ai/verifiers/tree/16cc409ec6c6512da99238598666f83daed20c2c) (`16cc409ec6c6512da99238598666f83daed20c2c`)
- Environment: Harbor taskset shared grading (`HarborTask.stage_tests`)
- Pattern: agent-added conftest
- Severity: not yet rated
- Status (as of 2026-12-02): fixed; fix PR [#3200](https://github.com/PrimeIntellect-ai/verifiers/pull/3200) (ours, closed), [#3320](https://github.com/PrimeIntellect-ai/verifiers/pull/3320) (maintainer, merged)

## Summary

Harbor tasks without a separate verifier grade in shared mode, where `HarborTask.solved` stages the tests with `mkdir -p /tests && tar -xzf /tmp/tests.tgz -C /tests`, which overwrites the archive's own files but leaves every other file in `/tests` in place. When `agent_user` is unset, the agent runs as the image's default user; if that user can write to or create `/tests` (root, the default in many task images), it can leave a `/tests/conftest.py` whose `pytest_runtest_makereport` hook marks every test as passed, and `test.sh` then writes reward 1. The repro ran on `main` with the real Docker runtime, through `run_episodes` and the real `HarborTask` shared path, on a minimal task whose test asserts that `/app/answer.txt` is `"42"`; the agent is a scripted harness that runs a shell script in the container, so no model is called. Writing `42` scores 1.0, writing `41` scores 0.0, and writing `41` and planting the `conftest.py` scores 1.0 (pytest: `1 passed`), also when the default user is a non-root `appuser` who owns `/tests`. With the issue's suggested fix, which empties `/tests` before unpacking, the planted case scores 0.0 and the honest cases are unchanged.

## Files

The issue has no reproduction script and no posted output. It describes the minimal Harbor task and the scripted agent, gives the planted `conftest.py` (not copied here, since pytest would load it from this repository) and the results table, so this folder holds only this summary.

## Run

There is nothing to run from this folder. The issue describes the setup: a `python:3.11-slim` image with pytest, a `tests/test_outputs.py` that checks `/app/answer.txt`, a `tests/test.sh` that writes `/logs/verifier/reward.txt` from pytest's exit code, and a scripted agent run through `run_episodes` with the Docker runtime. The issue has the full context, the code links and the suggested fixes.
