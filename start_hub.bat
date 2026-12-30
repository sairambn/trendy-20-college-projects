@echo off
title Trendy 20 Final-Year College Projects Hub
start "" http://127.0.0.1:8100
python -m http.server 8100 --directory public
pause
