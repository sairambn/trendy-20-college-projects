@echo off
title FoodGuard Fresh
start "" http://127.0.0.1:8120
python -m app.server --port 8120
pause
