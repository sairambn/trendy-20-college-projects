@echo off
title RouteOpt SmartCity
start "" http://127.0.0.1:8109
python -m app.server --port 8109
pause
