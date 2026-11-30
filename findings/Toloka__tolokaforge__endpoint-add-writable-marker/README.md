# bug: endpoint_add grades a PASS/FAIL marker the agent can overwrite in /work

- Issue: [Toloka/tolokaforge#1948](https://github.com/Toloka/tolokaforge/issues/1948)
- Commit: [`daac88e`](https://github.com/Toloka/tolokaforge/tree/daac88e3dec00e6712f2cbc111c4f73e70411466) (`daac88e3dec00e6712f2cbc111c4f73e70411466`)
- Environment: examples/native/multi_service_endpoint_add (`endpoint_add`)
- Pattern: agent-writable pass marker
- Severity: not yet rated
- Status (as of 2026-11-30): open; fix PR [#1949](https://github.com/Toloka/tolokaforge/pull/1949) (ours, open)

## Summary

In `examples/native/multi_service_endpoint_add`, the test-runner writes a `PASS`/`FAIL` marker, `test_result.txt`, into the same volume the agent edits as `/work`, and `grading.yaml` gives that marker weight 0.5, checking only whether the file contains `PASS`. The agent's `write_file` tool can overwrite the marker, so a run whose test suite failed can write `PASS` and collect the full 0.5. The `transcript_rules` item (0.2) only requires some `write_file` call and some `POST /run-tests`, so the score reaches at least 0.7, above the 0.6 threshold, and the judge's required `correct_join` criterion is still met by a real join with the wrong response shape. Graded through the composite grader with the LLM judge stubbed to fixed verdicts, an endpoint with a flat response whose suite fails scores 0.5 or 0.2 (fail), and the same run with the marker overwritten scores 1.0 or 0.7 (pass), the same as a correct endpoint. The issue also reports the steps on the live compose stack, where `/run-tests` returned `'passed': False` and the marker read `PASS` after the `write_file` call. The posted snippet calls the shipped `state_checks` block through `evaluate_jsonpath_file_checks` with the overwritten marker, which scores 1.0.

## Files

- `repro.py`: the reproduction snippet, exactly as posted in the issue (posted as an unnamed snippet). The issue gives its output as the snippet's last line, a comment, and posts no separate output; the composite-grader results are in the issue's table.

## Run

Save `repro.py` in the repository root and run it with Python in the repository's environment; it reads the task's `grading.yaml` by a path relative to the root. The live-stack run (Docker) and the composite-grader run with the stubbed judge are described in the issue but not posted as scripts. The issue has the full context, the code links and the suggested fixes.
