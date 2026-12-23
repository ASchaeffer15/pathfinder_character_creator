#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

echo "========================================================"
echo "  Pathfinder 2e Character Forge & AI Studio"
echo "========================================================"

PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  echo "[ERROR] python3 (3.10+) was not found in PATH."
  echo "Please install Python 3.10+ and re-run ./run_local.sh"
  exit 1
fi

if [ ! -d "venv" ]; then
  echo "[*] First-time setup: Creating virtual environment..."
  "$PYTHON_BIN" -m venv venv
  echo "[*] Installing lightweight Standard Mode dependencies..."
  ./venv/bin/python -m pip install --upgrade pip
  ./venv/bin/pip install -r requirements.txt
fi

# Open browser automatically after short delay if possible
(
  sleep 2
  if command -v open >/dev/null 2>&1; then
    open "http://localhost:8000"
  elif command -v xdg-open >/dev/null 2>&1; then
    xdg-open "http://localhost:8000" >/dev/null 2>&1 || true
  fi
) &

exec ./venv/bin/python run_app.py "$@"
