@echo off
title FinShield FraudAI — Port 8104
echo ====================================================================
echo  FinShield FraudAI - Real-Time Financial Fraud Detection Engine
echo  Starting server on http://127.0.0.1:8104 ...
echo ====================================================================
python -m app.server --port 8104
pause
