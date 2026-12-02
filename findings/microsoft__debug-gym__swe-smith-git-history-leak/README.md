# SWE-smith tasks expose the pre-bug code through git history (`git checkout HEAD~1 -- .`)

- Issue: [microsoft/debug-gym#397](https://github.com/microsoft/debug-gym/issues/397)
- Commit: [`3f72ecc`](https://github.com/microsoft/debug-gym/tree/3f72ecc400a11752fc68cf08428225b6ba01a99e) (`3f72ecc400a11752fc68cf08428225b6ba01a99e`)
- Environment: `SWESmithEnv` (`configs/swesmith.yaml`)
- Pattern: solution in git history
- Severity: not yet rated
- Status (as of 2026-12-02): fixed; fix PR [#398](https://github.com/microsoft/debug-gym/pull/398) (ours, merged)

## Summary

`SWESmithEnv` commits the bug patch on top of the code from before the bug, and the gold patch is that bug patch reversed, so for a patch that only changes tracked files `HEAD~1` holds the code the gold patch produces. With the `bash` tool from `configs/swesmith.yaml`, an agent can run `git checkout HEAD~1 -- .` and submit; `eval()` restores the test files from the index, which that command also updates, and grades the result in the same container. On five tasks driven with scripted tool calls through `env.step` in Docker, this scored exactly what the gold patch scores: 39/39, 18/18, 25/25 and 7/7 resolved on four tasks and 2223/2226 unresolved on feedparser, against 0 for a no-op. By the issue's count, 50,090 of the 50,103 tasks at the pinned dataset revision only modify or delete tracked files; the other 13 also add files, and the one tested (dvc) still scored like the gold patch. The image's `.git` also keeps the commit objects of the SWE-smith task branches after the remote is removed (202 in the tldextract image, 1,882 in the oauthlib image), so amending the commit or deleting refs would not be enough on its own.

## Files

The issue has no complete reproduction script and no posted output. It gives a five-line outline of the steps (create the environment from `configs/swesmith.yaml`, run `git checkout HEAD~1 -- .` with the `bash` tool, submit, assert resolved), which leaves out the imports, the config and the task data, and a table of results, so this folder holds only this summary.

## Run

There is nothing to run from this folder. To follow the issue's outline, build a task with `debug_gym.experiment.create_env` and the shipped `configs/swesmith.yaml` (Docker terminal), then send the `bash` and `submit` tool calls it shows through `env.step`. The issue has the full context, the code links and the suggested fixes.
