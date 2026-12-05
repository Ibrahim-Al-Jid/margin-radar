#!/usr/bin/env bash
# One command from a clean checkout to the report and the dashboard.
set -euo pipefail
cd "$(dirname "$0")/.."

python3 -m pip install -q -r requirements.txt
python3 -m margin_radar.cli fetch-data
python3 -m margin_radar.cli demo
