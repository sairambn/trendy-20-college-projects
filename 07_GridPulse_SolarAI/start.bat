@echo off
title GridPulse SolarAI
start "" http://127.0.0.1:8107
python -m app.server --port 8107
pause
