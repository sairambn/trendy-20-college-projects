@echo off
title CarbonTrack ESG
start "" http://127.0.0.1:8108
python -m app.server --port 8108
pause
