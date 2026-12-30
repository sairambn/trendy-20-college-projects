@echo off
title MedChain RxGuard
start "" http://127.0.0.1:8111
python -m app.server --port 8111
pause
