from resources_servers.imo_proofbench_judge.app import math_equal, search_boxed
from resources_servers.omniscience.app import parse_judge_grade as omniscience_grade
from resources_servers.ragtruth.app import _has_hallucination, _parse_response
from resources_servers.simpleqa.app import parse_judge_grade as simpleqa_grade

print([simpleqa_grade(t) for t in ("NOT ATTEMPTED", "NOT_ATTEMPTED", "Answer: B", "Answer: C")])
# ['A', 'A', 'A', 'A']
print([omniscience_grade(t) for t in ("D: NOT_ATTEMPTED", "C: PARTIAL_ANSWER", "NOT ATTEMPTED", "Answer: B")])
# ['A', 'A', 'A', 'A']
print([_has_hallucination(_parse_response(t)) for t in ("", "ok", '{"hallucination list": [', "{}")])
# [False, False, False, False]  -> reward 1.0 whenever is_halu is False
print(math_equal(" ", search_boxed(r"\boxed{ }")), math_equal(" ", r"\ "), math_equal(None, "None"))
# True True True
