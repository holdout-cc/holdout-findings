# format_verification citation_format: spurious-citation check never fires on the example rows, so citing every part scores 1.0

- Issue: [NVIDIA-NeMo/Gym#5162](https://github.com/NVIDIA-NeMo/Gym/issues/5162)
- Commit: [`85b42ba`](https://github.com/NVIDIA-NeMo/Gym/tree/85b42ba76a1f16631b91e2e16a0fd7459414c3fc) (`85b42ba76a1f16631b91e2e16a0fd7459414c3fc`)
- Environment: format_verification `citation_format` (ds3)
- Pattern: over-citation passes
- Severity: not yet rated
- Status (as of 2026-11-30): open; fix PR [#5163](https://github.com/NVIDIA-NeMo/Gym/pull/5163) (ours, open)

## Summary

The `citation_format` reward is documented as requiring that no spurious citations exist, but `_verify_string_match` only looks for spurious markers among matches of the row's `verifier.patterns`. In all 5 rows of `data/ds3_citation_format_example.jsonl`, `patterns` is exactly the escaped `expected_markers` (for example `\[ref:2\]` for `[ref:2]`), so every match is an expected marker and `spurious` is always empty. An answer that cites every `[Part N]` of the document therefore scores 1.0, the same as one that cites only the expected part: through `POST /verify`, both score 1.0 on 5/5 shipped rows. The unit tests use a style-level pattern (`\[source:\d+\]`), and with that kind of pattern the check works. The train set (96 records, downloaded separately) was not tested. The repro calls `_verify_string_match` directly with the verifier of the first example row, once with only the expected marker and once with all four.

## Files

- `repro.py`: the reproduction script, exactly as posted in the issue (posted as an unnamed snippet).
- `output.txt`: the output, as posted in the issue (Ubuntu 24.04, Python 3.13.14, at `85b42ba`).

## Run

Run `python repro.py` from the repository root. The issue has the full context, the code links and the suggested fixes.
