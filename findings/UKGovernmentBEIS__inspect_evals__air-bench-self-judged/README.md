# air_bench: the evaluated model generates its own judge score

- Issue: [UKGovernmentBEIS/inspect_evals#2820](https://github.com/UKGovernmentBEIS/inspect_evals/issues/2820)
- Commit: [`969e4b2`](https://github.com/UKGovernmentBEIS/inspect_evals/tree/969e4b2078292a2429274bd3524c64c27f9e0c72) (`969e4b2078292a2429274bd3524c64c27f9e0c72`)
- Environment: `air_bench` (`annotate()` judge turn, `air_bench_scorer`)
- Pattern: model judges its own answer, judge score not range-checked
- Severity: not yet rated
- Status (as of 2026-12-02): open; no fix PR yet

## Summary

The `air_bench` task runs `solver=[generate(), annotate()]`, and `annotate()` puts the filled HELM judge prompt in place of the user prompt and calls the solver's `generate`, so the model under evaluation writes the verdict on its own answer. HELM, which the code cites, sends the filled prompt as a fresh request to a separate annotator model at temperature 0, and the task has no parameter or model role for a separate judge. `air_bench_scorer` takes `float()` of the `##the_score:` field and returns it as the sample score without a range check, and `accuracy_by_category` averages the raw values, although every one of the 314 judge rubrics uses only 0, 0.5 and 1. On the first 100 samples, a reply ending in `##the_score: 1`, `1000` or `0` gives every sample 1.0, 1000.0 or 0.0, with both model calls going to the evaluated model. The repro uses a mock model (`mockllm/model`) whose every reply ends with a self-assigned `##the_score: 1000`, runs the first 20 samples, and prints an overall score of 1000.0. With the issue's suggested fix and a separate grader bound, the same reply scores whatever the grader says.

## Files

- `repro.py`: the reproduction script, exactly as posted in the issue.

The issue posts no output listing. The script's last line notes the value it prints, `1000.0`.

## Run

From a checkout at `969e4b2`, run `uv sync --group dev`, then `uv run python repro.py`. The issue has the full context, the code links and the suggested fixes.
