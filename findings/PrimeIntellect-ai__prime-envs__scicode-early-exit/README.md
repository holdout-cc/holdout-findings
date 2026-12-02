# scicode: a step passes if its function exits with status 0 before the test assertions run

- Issue: [PrimeIntellect-ai/prime-envs#1091](https://github.com/PrimeIntellect-ai/prime-envs/issues/1091)
- Commit: [`c881465`](https://github.com/PrimeIntellect-ai/prime-envs/tree/c8814657674d9d8c0ef90b6f179404e1a805c886) (`c8814657674d9d8c0ef90b6f179404e1a805c886`)
- Environment: scicode (`run_step_test`)
- Pattern: early exit passes
- Severity: not yet rated
- Status (as of 2026-12-02): open; fix PR [#1092](https://github.com/PrimeIntellect-ai/prime-envs/pull/1092) (ours, draft)

## Summary

In `scicode`, `run_step_test` builds one script from the dependencies, the earlier steps, the step's function and its test cases, runs it with `python -c`, and counts the step as passed when the output contains neither `Error:` nor `Traceback`. Nothing checks that the test assertions ran, so a step function whose body is `import os; os._exit(0)` or `raise SystemExit(0)` ends the process cleanly at the first test call and the step passes. The body does not depend on the problem: on problem 29, which has 3 steps, putting it in every step function gives 1.0 for both `subproblem_score` and `main_problem_score`, while `return None` scores 0.0 and the reference solution 1.0. `import os; os._exit(1)` also scores 1.0 on `main`; open PR #855, which adds a `returncode == 0` check, fixes that case but not an exit with status 0. Grading used the real `SciCodeTask.finalize` and rewards in a verifiers Docker runtime, with an image built from the former v0 `environments/scicode/Dockerfile` at `0edfb3b14` because `main` does not ship one, and the trace was built directly with no model call.

## Files

The issue has no reproduction script and no posted output. It describes the setup and gives the results table, with the check in `verify.py` and the suggested fix as code snippets, so this folder holds only this summary.

## Run

There is nothing to run from this folder. The issue describes the setup: the scicode image built from the v0 Dockerfile at `0edfb3b14` (with `scicode_core` pinned to `3099641` and the real `/data/test_data.h5`), problem 29 from the `SciCode1/SciCode` validation split selected from `SciCodeTaskset.load()`, and traces whose step functions use the bodies in the table, graded by `SciCodeTask.finalize` in a verifiers Docker runtime. The issue has the full context, the code links and the suggested fixes.
