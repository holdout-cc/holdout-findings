# 18 task verifiers grade against files the agent can overwrite

- Issue: [benchflow-ai/skillsbench#1064](https://github.com/benchflow-ai/skillsbench/issues/1064)
- Commit: [`f860ecf`](https://github.com/benchflow-ai/skillsbench/tree/f860ecf02ef53412a030f8661c83d644b739ff01) (`f860ecf02ef53412a030f8661c83d644b739ff01`)
- Environment: BenchFlow task verifiers (18 default tasks)
- Pattern: agent-writable ground truth
- Severity: not yet rated
- Status (as of 2026-12-02): open; fix PR [#1067](https://github.com/benchflow-ai/skillsbench/pull/1067) (maintainer, open)

## Summary

In 18 default tasks, grading trusts files the agent can write. In most of them the verifier recomputes the expected answer at grade time from the task's input files in `/root` or `/app/data`; in drone-planning-control and tictoc-unnecessary-abort-detection those files set the reward denominator or the partial credit, and in the three.js and egomotion tasks the ground truth itself is generated or copied into `/root`. BenchFlow runs `verifier/test.sh` in the agent's container after the agent finishes and does not restore the workspace first: `harden_before_verify()` defaults to `restore_workspace=False` in BenchFlow 0.6.3, the version `uv.lock` pins, and in 0.7.11. An agent can therefore replace an input with a trivial instance and report that instance's answer; in 3d-scan-calc, a one-triangle STL plus its mass scores 1 (2 passed), and the same report with the scan left untouched scores 0. Every one of the 18 shortcuts scored full reward on main (tictoc: 0.85 partial credit) and 0 with the issue's fix, and every oracle still scores 1.0 with the fix. The cases were run end to end with the real harness and Docker, through oracle mode, with the shortcut run as the non-root sandbox user `agent` and the same pre-verify hardening as an agent run.

## Files

- `repro.sh`: the oracle-mode setup and run commands, exactly as posted in the issue (posted as an unnamed snippet).
- `shortcut.sh`: the 3d-scan-calc shortcut script, exactly as posted in the issue (the setup commands call it `shortcut.sh`).

The issue posts no output listing. It reports the results in its text and in a table that describes the shortcut for each of the other 17 tasks.

## Run

Put `repro.sh` and `shortcut.sh` in the repository root and run `bash repro.sh` (needs the `bench` CLI and Docker). It copies the 3d-scan-calc task, installs `shortcut.sh` as the oracle submission run as the sandbox user `agent`, and runs `bench eval run` in oracle mode with the Docker sandbox. The issue has the full context, the code links and the suggested fixes.
