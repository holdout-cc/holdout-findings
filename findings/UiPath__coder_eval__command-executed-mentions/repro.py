from datetime import datetime
from coder_eval.criteria.command_executed import CommandExecutedChecker
from coder_eval.evaluation.checker import SuccessChecker
from coder_eval.models import CommandExecutedCriterion
from coder_eval.models.results import TurnRecord
from coder_eval.models.telemetry import CommandTelemetry

def score(crit, tool, params):
    call = CommandTelemetry(tool_name=tool, tool_id="t", timestamp=datetime.now(), parameters=params, result_status="success")
    turn = TurnRecord(iteration=1, user_input="p", agent_output="done", commands=[call])
    return SuccessChecker(sandbox=None).check(crit, turn_records=[turn]).score, CommandExecutedChecker().live_verdict(crit, [turn])

deploy = CommandExecutedCriterion(description="deployed", command_pattern=r"uip\s+solution\s+deploy", require_success=True)
for tool, params in [("TodoWrite", {"todos": [{"content": "Run uip solution deploy", "status": "pending"}]}),
                     ("Grep", {"pattern": "uip solution deploy", "path": "."}),
                     ("Write", {"file_path": "NOTES.md", "content": "Next: uip solution deploy"})]:
    print(score(deploy, tool, params), tool)

ran = CommandExecutedCriterion(description="ran app", tool_name="Bash", command_pattern=r"python app\.py", require_success=True)
for cmd in ["echo 'python app.py'", "# python app.py", "true || python app.py",
            "python app.py 2>&1 | tail -n 5", "python app.py; true"]:
    print(score(ran, "Bash", {"command": cmd}), cmd)
