#!/usr/bin/env bash
# Rebuild everything from scratch: data, features, detection results, alert queues.
set -euo pipefail
cd "$(dirname "$0")"
PYTHON=${PYTHON:-python}

$PYTHON src/generate_data.py
$PYTHON src/generate_data.py --variant stealth
$PYTHON src/features.py > /dev/null
$PYTHON src/features.py _stealth > /dev/null
$PYTHON src/run_detection.py | tee reports/results_baseline.txt
$PYTHON src/run_detection.py _stealth | tee reports/results_stealth.txt
$PYTHON src/triage.py
$PYTHON src/triage.py _stealth

echo "Done. See the reports folder."