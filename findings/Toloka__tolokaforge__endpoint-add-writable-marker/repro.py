import yaml
from tolokaforge.core.grading.jsonpath_evaluators import evaluate_jsonpath_file_checks

g = yaml.safe_load(open("examples/native/multi_service_endpoint_add/dataset/tasks/endpoint_add/grading.yaml"))
print(evaluate_jsonpath_file_checks(
    g["state_checks"]["jsonpaths"],
    {"/env/fs/agent-visible/test_result.txt": "PASS"},  # the marker after step 3
))
# (1.0, 'PASS: the real test suite passed (testrunner wrote PASS)')
