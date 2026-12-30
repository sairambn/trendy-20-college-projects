@echo off
title HireFair ATS
start "" http://127.0.0.1:8119
python -m app.server --port 8119
pause
