@echo off
title TrafficFlow Signal
start "" http://127.0.0.1:8110
python -m app.server --port 8110
pause
