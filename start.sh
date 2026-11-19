#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if [ ! -x ".venv/bin/python" ]; then
  echo "Erstelle virtuelle Python-Umgebung (.venv)..."
  python3 -m venv .venv
  echo "Installiere Abhängigkeiten aus requirements.txt..."
  .venv/bin/python -m pip install -r requirements.txt
fi

exec .venv/bin/python run.py "$@"
