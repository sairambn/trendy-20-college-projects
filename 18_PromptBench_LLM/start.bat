@echo off
title PromptBench LLM
start "" http://127.0.0.1:8118
python -m app.server --port 8118
pause
