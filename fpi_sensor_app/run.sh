#!/usr/bin/env bash
# Start the app (Linux / macOS). Runs setup the first time. Then open http://localhost:8000
#   HOST=0.0.0.0 PORT=9000 ./run.sh        to listen on another address / port
set -euo pipefail
cd "$(dirname "$0")"
[ -f .venv/.fpi_ready ] || ./setup.sh
HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-8000}"
echo "==> FPI Temperature Sensor on http://localhost:${PORT}   (Ctrl+C to stop)"
if [ "${NO_BROWSER:-0}" != "1" ] && command -v xdg-open >/dev/null; then (sleep 4; xdg-open "http://localhost:${PORT}" >/dev/null 2>&1 || true) & fi
cd backend
exec ../.venv/bin/python -m uvicorn api.app:app --host "$HOST" --port "$PORT"
