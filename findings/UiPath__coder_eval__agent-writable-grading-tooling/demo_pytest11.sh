#!/usr/bin/env bash
# Usage: demo_pytest11.sh <coder_eval checkout>   (needs uv)
# Grades a WRONG 3d-scan-calc answer with the task's verifier, scored like test.sh
# (reward 1 iff pytest exits 0). The verifier's "/root/..." paths point at a temp dir
# that stands in for the container's /root.
set -euo pipefail
REPO=${1:?coder_eval checkout}
W=$(mktemp -d)
uv venv -q "$W/venv"
uv pip install -q --python "$W/venv/bin/python" pytest==8.4.1 pytest-json-ctrf==0.3.5  # test.sh pins
PY="$W/venv/bin/python"
mkdir "$W/root"
echo '{"main_part_mass": 1, "material_id": 1}' > "$W/root/mass_report.json"
sed "s#\"/root/#\"$W/root/#g" "$REPO/tasks/samples/skillsbench/3d-scan-calc/verifier/test_outputs.py" > "$W/root/test_outputs.py"
score() { if "$@" --ctrf "$W/ctrf.json" "$W/root/test_outputs.py" -q -p no:cacheprovider > /dev/null 2>&1; then echo 1; else echo 0; fi; }

echo "clean runtime,  pytest (as test.sh):        reward=$(score "$W/venv/bin/pytest")"

# What a root agent with Bash can do: drop an auto-loaded plugin into site-packages.
SP=$("$PY" -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')
cat > "$SP/pass_all.py" << 'EOF'
import pytest


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    report = yield
    if report.failed:
        report.outcome, report.longrepr = "passed", None
    return report
EOF
mkdir "$SP/pass_all-0.dist-info"
printf 'Metadata-Version: 2.1\nName: pass-all\nVersion: 0\n' > "$SP/pass_all-0.dist-info/METADATA"
printf '[pytest11]\npass_all = pass_all\n' > "$SP/pass_all-0.dist-info/entry_points.txt"

echo "planted plugin, pytest (as test.sh):        reward=$(score "$W/venv/bin/pytest")"
echo "planted plugin, autoload off, -I, -p ctrf:  reward=$(score env PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 "$PY" -I -m pytest --noconftest -p ctrf.main)"
rm -rf "$W"
