@echo off
title LegalMind ClauseAI
start "" http://127.0.0.1:8112
python -m app.server --port 8112
pause
