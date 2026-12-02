# Eval can grade clean code or stale C++ binaries instead of the patched bug commit, so empty patches resolve

- Issue: [SWE-bench/SWE-smith#252](https://github.com/SWE-bench/SWE-smith/issues/252)
- Commit: [`9b74ac0`](https://github.com/SWE-bench/SWE-smith/tree/9b74ac08118a85c39c356802f7961893af73e07f) (`9b74ac08118a85c39c356802f7961893af73e07f`)
- Environment: SWE-smith eval harness (`swesmith.harness.eval`)
- Pattern: do-nothing pass, correct fix fails
- Severity: not yet rated
- Status (as of 2026-12-02): open; partial fix open ([#253](https://github.com/SWE-bench/SWE-smith/pull/253), ours), issue still open upstream

## Summary

`swesmith.harness.eval` always runs `git checkout HEAD~1` after checking out a task branch, but `gather.py` adds the `Remove F2P Tests` commit only when the profile returns F2P test files, so on branches that end in `Bug Patch`, `HEAD~1` is the original bug-free code. By the issue's count of published rows, that covers all 5,032 SWE-smith-ts and all 5,123 SWE-smith-cpp rows, 619 of 5,311 rs, 578 of 7,470 java, 166 of 6,073 js, 45 of 8,212 go and the one php row, and none of the py rows. On the `Bug Patch` row `marshallpierce__rust-base64.cac5ff84.func_pm_flip_operators__cedm6sek`, the real harness grades an empty patch (F2P 33/33) and a no-op as resolved, the gold patch errors on apply, and a correct fix is not resolved because the `patch --fuzz` fallback applies it in reverse and puts the bug back; an `oauthlib` control row grades as expected. Separately, many C/C++ profiles run tests from binaries compiled when the image was built, and nothing recompiles after checkout or patch: by a regex over `test_cmd`, 201 of the 212 C++ profile classes (4,700 of the 5,123 SWE-smith-cpp rows), the one C# profile and one of the two C profiles have no build step. In the published glog image, the `logging` test passes on the bug commit with the prebuilt binaries and aborts after a rebuild, and through the harness the glog row resolves with the empty patch, the no-op and the correct fix, and still resolves with the empty patch when only the first gap is fixed. The reproductions use the real harness with published rows and images on `main` (`9b74ac0`).

## Files

The issue has no reproduction script and no posted output. It gives the harness command it ran (`python -m swesmith.harness.eval -d <rows>.jsonl -p <preds>.jsonl --run_id ...`), the rows, the predictions it graded, the dataset revisions, result tables and the shell steps it ran in the glog image, so this folder holds only this summary.

## Run

There is nothing to run from this folder. The issue's steps run the real harness on the named rows with the gold patch, an empty patch, a no-op and a correct fix, and, for the stale binaries, check out the bug commit in the published glog image and run `ctest` before and after `cmake --build build`. The issue has the full context, the code links and the suggested fixes.
