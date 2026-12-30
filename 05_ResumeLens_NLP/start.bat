@echo off
title ResumeLens NLP — Semantic Resume-Job Matching Engine
echo ============================================================
echo   ResumeLens NLP v1.0.0
echo   Starting offline server on http://127.0.0.1:8105
echo ============================================================
setlocal
cd /d "%~dp0"
if "%PORT%"=="" set PORT=8105
python app\server.py --port %PORT%
if errorlevel 1 (
  echo.
  echo [ERROR] Python failed to start. Ensure Python 3.9+ is installed and in PATH.
  pause
)
