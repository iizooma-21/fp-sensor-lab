@echo off
REM One-time setup (Windows): creates .venv and installs everything. Safe to re-run.
setlocal
cd /d "%~dp0"
set "PYCMD="
where py >nul 2>nul && set "PYCMD=py -3"
if not defined PYCMD where python >nul 2>nul && set "PYCMD=python"
if not defined PYCMD (
  echo Python 3.10+ was not found. Install it from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH" during installation, then run this again.
  exit /b 1
)
%PYCMD% -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" || (echo Python 3.10 or newer is required. & exit /b 1)
echo =^> Creating virtual environment in .venv
%PYCMD% -m venv .venv || exit /b 1
set "VPY=.venv\Scripts\python.exe"
"%VPY%" -m pip install --upgrade pip -q
echo =^> Installing PyTorch (CPU build)
"%VPY%" -m pip install -q torch --index-url https://download.pytorch.org/whl/cpu || "%VPY%" -m pip install -q torch || exit /b 1
echo =^> Installing the API dependencies
"%VPY%" -m pip install -q -r backend\requirements.txt || exit /b 1
"%VPY%" -c "import torch, fastapi; print('   torch', torch.__version__)" || exit /b 1
type nul > .venv\.fpi_ready
echo =^> Setup complete. Start the app with run.bat
exit /b 0
