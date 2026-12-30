@echo off
title AgriSense SmartFarm — Precision Agriculture AI (Port 8103)
cd /d "%~dp0"
echo Starting AgriSense SmartFarm on http://127.0.0.1:8103 ...
python -m app.server --port 8103
pause
