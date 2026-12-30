@echo off
title ChurnRadar B2B
start "" http://127.0.0.1:8115
python -m app.server --port 8115
pause
