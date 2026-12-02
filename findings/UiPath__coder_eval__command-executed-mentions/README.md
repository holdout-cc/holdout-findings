# command_executed counts commands that were only mentioned, or that failed behind the shell

- Issue: [UiPath/coder_eval#241](https://github.com/UiPath/coder_eval/issues/241)
- Commit: [`a253f34`](https://github.com/UiPath/coder_eval/tree/a253f3478ac0f51aa9bcd200237807f24d7650b3) (`a253f3478ac0f51aa9bcd200237807f24d7650b3`)
- Environment: `command_executed` criterion (`require_success: true`)
- Pattern: substring match, tool-call success only
- Severity: not yet rated
- Status (as of 2026-12-02): acknowledged; partial fix merged ([#242](https://github.com/UiPath/coder_eval/pull/242), ours), issue still open upstream

## Summary

The rubric tells task authors to use `command_executed` with `require_success: true` when a command's success is graded. With the default `tool_name: null`, the command pattern is also searched in the JSON parameters of every non-shell tool, so a TodoWrite item, a Grep or a written notes file that names the command counts as running it. A Bash call that only contains the text (`echo 'python app.py'`, `# python app.py`, `true || python app.py`) also matches, and `require_success` reads the success of the whole tool call, so `python app.py 2>&1 | tail -n 5` and `python app.py; true` count as successful when `app.py` crashes. The posted criterion-level snippet (no model, no network) scores eight successful tool calls, and the issue reports that every line prints `(1.0, 'pass')`: score 1.0 and a live pass that can end an early-stop run. Through the full `coder-eval run` pipeline on the three in-repo `tasks/early_stop_*.yaml` tasks, with the agent replaced by a scripted agent, an empty `app.py` plus `echo python app.py` and a crashing `app.py` piped through `tail` both score SUCCESS 1.000 on all three tasks, and an `echo` alone with no `app.py` scores SUCCESS 0.500 on two of them. The same text also trips a `max_count: 0` guard, so a note that says "do not run X" fails it.

## Files

- `repro.py`: the criterion-level reproduction script, exactly as posted in the issue (posted as an unnamed snippet). The issue posts no output block; it states that every line prints `(1.0, 'pass')` and gives the full-pipeline results as a table.

## Run

From a checkout at `a253f34`, run `uv sync --extra dev`, save `repro.py` in the repository root and run it with `.venv/bin/python repro.py`. The full-pipeline run used a scripted agent that the issue does not include. The issue has the full context, the code links and the suggested fixes.
