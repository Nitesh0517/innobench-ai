#!/bin/bash
set -u
mkdir -p /logs/verifier
cd /app
cp /tests/test_feature.py /app/tests/test_feature.py

python -m pytest -p no:cacheprovider -v --tb=short tests/test_feature.py > /logs/verifier/feature_pytest.log 2>&1
FEATURE_EXIT=$?

P2P_FILES=$(python -c 'import json; print(" ".join(json.load(open("/tests/pass_to_pass.json"))["test_files"]))')
python -m pytest -p no:cacheprovider -v --tb=short $P2P_FILES > /logs/verifier/regression_pytest.log 2>&1
REG_EXIT=$?

if [ "$FEATURE_EXIT" -eq 0 ] && [ "$REG_EXIT" -eq 0 ]; then
    echo "1" > /logs/verifier/reward.txt
else
    echo "0" > /logs/verifier/reward.txt
fi

python -c '
import json, sys
f_exit = int(sys.argv[1])
r_exit = int(sys.argv[2])
payload = {
    "reward": 1 if (f_exit == 0 and r_exit == 0) else 0,
    "feature_exit_code": f_exit,
    "regression_exit_code": r_exit,
}
with open("/logs/verifier/evaluation_summary.json", "w", encoding="utf-8") as fh:
    json.dump(payload, fh, indent=2, sort_keys=True)
' "$FEATURE_EXIT" "$REG_EXIT"

exit 0
