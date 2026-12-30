@echo off
title DisasterAlert Net
start "" http://127.0.0.1:8117
python -m app.server --port 8117
pause
