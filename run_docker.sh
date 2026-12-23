#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

echo "========================================================"
echo "  Pathfinder 2e Character Forge & AI Studio (Docker)"
echo "========================================================"

if [ ! -f ".env" ] && [ -f ".env.example" ]; then
  cp ".env.example" ".env"
  echo "[*] Created default .env from .env.example (edit .env to change AI_MODE, PORT, or HF_TOKEN)."
fi

AI_MODE="standard"
PORT="8000"

if [ -f ".env" ]; then
  while IFS='=' read -r raw_key raw_val; do
    key="$(echo "${raw_key:-}" | xargs)"
    [ -z "$key" ] && continue
    case "$key" in
      \#*) continue ;;
      AI_MODE) val="$(echo "${raw_val:-}" | tr -d '\r' | xargs)"; [ -n "$val" ] && AI_MODE="$val" ;;
      PORT) val="$(echo "${raw_val:-}" | tr -d '\r' | xargs)"; [ -n "$val" ] && PORT="$val" ;;
    esac
  done < ".env"
fi

mode_lower="$(echo "$AI_MODE" | tr '[:upper:]' '[:lower:]')"
echo "[*] Active AI_MODE : $mode_lower"
echo "[*] Web UI URL     : http://localhost:$PORT"

case "$mode_lower" in
  gpu)
    export INSTALL_AI=true
    echo "[*] Launching with local AI packages + NVIDIA GPU passthrough..."
    exec docker compose -f docker-compose.yml -f docker-compose.gpu.yml up --build
    ;;
  cpu)
    export INSTALL_AI=true
    echo "[*] Launching with local AI packages (CPU Mode)..."
    exec docker compose -f docker-compose.yml up --build
    ;;
  *)
    export INSTALL_AI=false
    echo "[*] Launching in lightweight Standard Mode (Zero-Latency PF2e Engine + RAG)..."
    exec docker compose -f docker-compose.yml up --build
    ;;
esac
