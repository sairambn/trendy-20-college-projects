@echo off
title StockIQ Forecast
start "" http://127.0.0.1:8114
python -m app.server --port 8114
pause
