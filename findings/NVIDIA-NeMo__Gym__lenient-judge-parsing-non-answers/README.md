# simpleqa, omniscience, ragtruth, imo_proofbench_judge: lenient parsing gives reward 1.0 to non-answers

- Issue: [NVIDIA-NeMo/Gym#5430](https://github.com/NVIDIA-NeMo/Gym/issues/5430)
- Commit: [`0c7ac51`](https://github.com/NVIDIA-NeMo/Gym/tree/0c7ac5119c99e0aa0dfeda7be59157c589680ffd) (`0c7ac5119c99e0aa0dfeda7be59157c589680ffd`)
- Environment: simpleqa, omniscience, ragtruth, imo_proofbench_judge
- Pattern: judge parse default, blank gold matches
- Severity: not yet rated
- Status (as of 2026-12-02): open; fix PR [#5431](https://github.com/NVIDIA-NeMo/Gym/pull/5431) (ours, open)

## Summary

Four verifiers can give reward 1.0 to non-answers. In simpleqa and omniscience, `parse_judge_grade` falls back to the first of A, B, C (and D) that appears anywhere in the judge text, so the A in `ATTEMPTED`, `PARTIAL` or `Answer` turns judge replies such as `NOT ATTEMPTED`, `C: PARTIAL_ANSWER` or `Answer: B` into grade A, which scores 1.0. In ragtruth, an empty reply, plain text, truncated JSON or `{}` is read as "no hallucination", so it scores 1.0 on every case labelled clean, which is 1,732 of the 2,675 test cases. In imo_proofbench_judge, the expected short answer is a single space on 33 of the 60 IMO-ProofBench problems, and a reply of just `\boxed{ }` matches it in `math_equal` and scores 1.0 without the judge being called. The issue also ran these cases through each server's real `verify()`, with only the judge HTTP call mocked, and controls such as `B: INCORRECT` scored 0.0. The posted repro calls the four parsing and matching functions directly, with no model server or external API.

## Files

- `repro.py`: the reproduction script, exactly as posted in the issue (posted as an unnamed snippet).

The issue posts no separate output: the expected result of each `print` is given as a comment under it in the script, so this folder has no `output.txt`.

## Run

From the repository root, after `uv sync --extra dev` and installing `imo_proofbench_judge/requirements.txt`, run `python repro.py` and compare each printed line with the comment under it. The issue has the full context, the code links and the suggested fixes.
