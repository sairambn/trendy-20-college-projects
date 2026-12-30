@echo off
title CyberAudit OWASP
start "" http://127.0.0.1:8116
python -m app.server --port 8116
pause
