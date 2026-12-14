@echo off
REM Start the app (Windows). Runs setup the first time, then opens http://localhost:8000
REM   set PORT=9000 ^& run.bat     to use another port
setlocal
cd /d "%~dp0"
if not exist ".venv\.fpi_ready" (
  call "%~dp0setup.bat"
  if errorlevel 1 ( echo Setup failed, see the messages above. & pause & exit /b 1 )
)
if not defined HOST set "HOST=127.0.0.1"
if not defined PORT set "PORT=8000"
echo =^> FPI Temperature Sensor on http://localhost:%PORT%   (close this window or press Ctrl+C to stop)
if not "%NO_BROWSER%"=="1" start "" /min cmd /c "ping -n 5 127.0.0.1 >nul & start http://localhost:%PORT%"
cd backend
"..\.venv\Scripts\python.exe" -m uvicorn api.app:app --host %HOST% --port %PORT%
if errorlevel 1 pause
