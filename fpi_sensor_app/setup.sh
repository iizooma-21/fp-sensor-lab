#!/usr/bin/env bash
# One-time setup (Linux / macOS): creates .venv and installs everything. Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"
command -v "$PY" >/dev/null || { echo "Python 3.10+ not found. Install it (e.g. sudo apt install python3 python3-venv)."; exit 1; }
"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' || { echo "Python 3.10 or newer is required."; exit 1; }
echo "==> Creating virtual environment in .venv"
"$PY" -m venv .venv
VPY=.venv/bin/python
"$VPY" -m pip install --upgrade pip -q
echo "==> Installing PyTorch (CPU build)"
"$VPY" -m pip install -q torch --index-url https://download.pytorch.org/whl/cpu || "$VPY" -m pip install -q torch
echo "==> Installing the API dependencies"
"$VPY" -m pip install -q -r backend/requirements.txt
"$VPY" -c "import torch, fastapi, PIL, numpy; print('   torch', torch.__version__, '| fastapi', fastapi.__version__)"
touch .venv/.fpi_ready
echo "==> Setup complete. Start the app with ./run.sh"
