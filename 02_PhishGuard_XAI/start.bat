@echo off
setlocal
cd /d "%~dp0"
set PORT=8102
if not "%~1"=="" set PORT=%~1
echo Starting PhishGuard XAI on http://127.0.0.1:%PORT%
python -m app.server --port %PORT%
endlocal
