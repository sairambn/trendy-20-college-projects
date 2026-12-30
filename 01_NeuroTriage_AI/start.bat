@echo off
title NeuroTriage AI — Clinical Emergency Triage Server
cd /d "%~dp0"
set PORT=8101
echo ============================================================
echo   Starting NeuroTriage AI on http://127.0.0.1:%PORT%
echo   Close this window or press Ctrl+C to stop.
echo ============================================================
start "" "http://127.0.0.1:%PORT%"
python app/server.py --port %PORT%
pause
