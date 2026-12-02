# hotpotqa_qa: hedged answers receive full /verify reward under substring scoring

- Issue: [NVIDIA-NeMo/Gym#5070](https://github.com/NVIDIA-NeMo/Gym/issues/5070)
- Commit: [`4d82848`](https://github.com/NVIDIA-NeMo/Gym/tree/4d828481ca5d1c8fc2dcacb99fc8f278402a42da) (`4d828481ca5d1c8fc2dcacb99fc8f278402a42da`)
- Environment: hotpotqa_qa (`is_correct_strict` reward)
- Pattern: substring match
- Severity: not yet rated
- Status (as of 2026-12-02): fixed; fix PR [#5172](https://github.com/NVIDIA-NeMo/Gym/pull/5172) (ours, merged); note: the fix adds an opt-in `reward_metric: answer_em`; the default is still `is_correct_strict`, so hedged answers still score 1.0 unless `answer_em` is selected

## Summary

`/verify` in `hotpotqa_qa` uses `is_correct_strict` as its reward, and that function accepts the gold answer when it appears within a longer answer, including one that also names a competing answer or rejects the gold. In the repro, `blue or red` and `blue is wrong; red is correct` both get reward 1.0 for the gold `blue`, and `yes or no` gets 1.0 for the gold `yes`, while exact match is 0 for all three; the plain wrong answers `red` and `no` get 0.0. The resource server README documents this substring rule as a faithful port of the NeMo Skills metric, so the issue asks whether the same metric should also serve as a training reward, not whether it is implemented incorrectly. The issue does not measure how often such answers occur in training. The repro calls the environment's own `verify()` on seven gold and answer pairs, with no model call.

## Files

- `repro.py`: the reproduction script, exactly as posted in the issue (posted as an unnamed snippet).
- `output.txt`: the output, as posted in the issue (at `4d82848`).

## Run

Run `python repro.py` from the repository root, with the repository's Python 3.13 dependencies installed. It makes no model call. The issue has the full context, the code links and the suggested fixes.
