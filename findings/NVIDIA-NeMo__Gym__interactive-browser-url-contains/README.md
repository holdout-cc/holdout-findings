# interactive_browser: url_contains accepts any URL that contains the target text, e.g. data:text/html,about.html

- Issue: [NVIDIA-NeMo/Gym#5069](https://github.com/NVIDIA-NeMo/Gym/issues/5069)
- Commit: [`4d82848`](https://github.com/NVIDIA-NeMo/Gym/tree/4d828481ca5d1c8fc2dcacb99fc8f278402a42da) (`4d828481ca5d1c8fc2dcacb99fc8f278402a42da`)
- Environment: interactive_browser (`url_contains` tasks)
- Pattern: substring match
- Severity: not yet rated
- Status (as of 2026-11-30): open; fix PR [#5071](https://github.com/NVIDIA-NeMo/Gym/pull/5071) (ours, draft)

## Summary

`_score` grades a `url_contains` task as `float(gt["url_contains"] in url)`, which matches the documented contract, and `browser_navigate` accepts any URL. A policy can therefore put the target text into a URL without reaching the target page. On the first row of `data/example.jsonl` (target `about.html`), navigating to `data:text/html,about.html` or to the start page with `#about.html` appended scores 1.0, the same as clicking through to the About page, while finishing on the home page scores 0.0. The live-web rows were not navigated; a direct `verify()` test with a stub browser reporting `https://example.com/iana.org` scores 1.0 for the `iana.org` row. `url_contains` grades 3 of the 5 rows in `data/example.jsonl` and 2 of the 3 rows in `data/example_remote.jsonl`. The repro runs the real server with a local Chromium on local pages only, and scripts the four episodes in place of a model.

## Files

- `repro.py`: the reproduction script, exactly as posted in the issue.
- `output.txt`: the output, as posted in the issue (Ubuntu 24.04, Python 3.13.14, Playwright 1.62.0, at `4d82848`).

## Run

Set up with `uv sync --extra dev`, `uv pip install "playwright>=1.62,<1.63"` and `python -m playwright install chromium`, then save `repro.py` in the repository root and run `python repro.py`. The issue has the full context, the code links and the suggested fixes.
