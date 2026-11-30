# Remaining reward-hack vectors after #233 / PR #237: grading runs agent-writable tooling and the task-dir verifier in the agent's container

- Issue: [UiPath/coder_eval#238](https://github.com/UiPath/coder_eval/issues/238)
- Commit: [`a253f34`](https://github.com/UiPath/coder_eval/tree/a253f3478ac0f51aa9bcd200237807f24d7650b3) (`a253f3478ac0f51aa9bcd200237807f24d7650b3`)
- Environment: skillsbench samples (`run_command` verifier in the agent's container)
- Pattern: agent-writable verifier runtime, agent-writable ground truth
- Severity: not yet rated
- Status (as of 2026-11-30): open; no fix PR yet

## Summary

Each skillsbench sample's `run_command` criterion copies `$TASK_DIR/verifier` and runs `bash /verifier/test.sh` inside the agent's container, which runs as root, and the agent has Bash. The issue records three vectors that remain after PR #237 fixed #233. First, `test.sh` runs `pytest` from `PATH` and writes reward 1 if it exits 0, and its `pip3 install` line keeps an already-installed pytest, so the agent can replace the `pytest` entry point, install an auto-loaded `pytest11` plugin or edit site-packages. Second, the task-dir copy of the verifier, which holds the expected values after #237, is at mode 000 only during `communicate`; root keeps `CAP_FOWNER` and can chmod it back, and the pre-grade digest check covers only the reference dir. Third, two `dialogue-parser` tests read `/app/script.txt`, which the agent can write, and `dynamic_script_sample` passes with nothing to sample once every `Speaker: text -> Target` line is removed. The posted demo, run in a venv rather than the container, grades a wrong `3d-scan-calc` answer with the task's verifier, scored as `test.sh` scores it: reward 0 on a clean runtime, 1 after planting a plugin that turns failed tests into passes, and 0 with plugin autoload off and a pinned interpreter. The second and third vectors are from code reading and were not run in Docker.

## Files

- `demo_pytest11.sh`: the demo script, exactly as posted in the issue (the filename is the one in its usage line).
- `output.txt`: the output, as posted in the issue (at `a253f34`; the issue says it is the same with #237 applied).

## Run

Run `bash demo_pytest11.sh <path to coder_eval checkout>` on Linux or macOS (a POSIX shell script; needs `uv`; the script creates a temporary venv with pytest 8.4.1 and pytest-json-ctrf 0.3.5, as pinned by `test.sh`). The issue has the full context, the code links and the suggested fixes.
