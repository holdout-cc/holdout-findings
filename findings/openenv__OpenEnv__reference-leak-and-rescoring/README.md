# qed_math_env sends the answer-mode reference to the agent; reasoning_gym_env and finqa_env keep scoring answers after done

- Issue: [openenv/OpenEnv#1551](https://github.com/openenv/OpenEnv/issues/1551)
- Commit: [`9c63763`](https://github.com/openenv/OpenEnv/tree/9c6376390489f28e0e545cf74a277064e7edd52f) (`9c6376390489f28e0e545cf74a277064e7edd52f`)
- Environment: `qed_math_env`, `reasoning_gym_env`, `finqa_env`
- Pattern: reference answer leaked, answer rescored after done
- Severity: not yet rated
- Status (as of 2026-11-30): fixed; fix PR [#1552](https://github.com/openenv/OpenEnv/pull/1552) (ours, merged)

## Summary

The issue covers three environments that can give reward 1.0 without the task being solved. In `qed_math_env` answer mode, `reset()` and the `get_problem` MCP tool return the grading reference to the agent as `reference_solution`; on MATH-500, where all 500 rows are routed to answer mode, submitting that reference verbatim scores 1.0 on 391 rows and 0.0 on 109. In `reasoning_gym_env`, `step()` returns `done=True` with `correct_answer` but keeps the current item, so a later answer in the same episode is scored again: `answer("x")` and then the revealed `"292"` score 0.0 and then 1.0, and `_resolve_env_reward`, which takes the last non-`None` reward, resolves the episode to 1.0, while a correct answer followed by one extra call resolves to 0.0. In `finqa_env`, `submit_answer` returns `done=True` with `ground_truth` in the metadata, but later submissions are still scored, including after `max_steps` is reached: `submit_answer("0")` then the returned value scores 0.0 then 1.0, and after three `get_descriptions` calls end the episode at `max_steps`, a submission of the returned value still scores 1.0. The rescoring cases affect loops that keep stepping after `done`, such as a black-box runner behind `SessionMCPBridge`, a custom loop or a raw WebSocket client; the white-box `MCPHarnessAdapter` stops at `done` and is not affected. All three were reproduced on `main` with each environment's own server under uvicorn and its own client.

## Files

The issue has no reproduction script and no posted output. It describes each repro setup (the server, the dataset and the calls made) and gives the results in tables, so this folder holds only this summary.

## Run

There is nothing to run from this folder. For each environment the issue gives the app, dataset and settings it served under uvicorn (`HuggingFaceH4/MATH-500` test split for `qed_math_env`, `leg_counting` with seed 1 for `reasoning_gym_env`, `snorkelai/finqa-data` with `FINQA_MAX_STEPS=3` for `finqa_env`; the 500-row count for `qed_math_env` came from an in-process loop) and the client calls in each episode. The issue has the full context, the code links and the suggested fixes.
