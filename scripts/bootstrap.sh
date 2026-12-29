#!/bin/sh
# Isolate core Python; configure KiCad Python separately with PCB_AGENT_KICAD_PYTHON.
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
VENV=${1:-"$ROOT/.venv"}
python3 -m venv "$VENV"
"$VENV/bin/python" -m pip install -r "$ROOT/requirements.txt"
"$VENV/bin/python" "$ROOT/scripts/doctor.py"
