# FinShield FraudAI — Real-Time Financial Fraud Detection & Anomaly Scoring Engine

> **Final-Year College Project (FinTech / Data Science / AI-ML)** · Zero external pip/CDN dependencies · Runs 100% offline · Default port `8104`

## Overview
**FinShield FraudAI** is a real-time payment-fraud monitoring and investigation platform that scores transactions using a multi-signal anomaly ensemble: **MAD-based Modified Z-score**, **Haversine geo-impossible travel velocity**, **rolling 1-hour burst velocity**, circadian odd-hour checks, risky MCC detection, new device/VPN risk, and card-testing patterns. Analysts get instant XAI reason codes (`APPROVE` / `STEP_UP_OTP` / `MANUAL_REVIEW` / `BLOCK`) plus an interactive **Threshold & ROC/AUC Evaluation Lab**.

## Key Features
- **Haversine Impossible Travel Detector**: calculates great-circle distance and km/h between consecutive customer transactions; flags physically impossible jumps (`>900 km/h`).
- **Modified Z-Score (MAD)**: robust outlier detection against customer historical spend without distortion from prior anomalies.
- **Interactive Threshold & ROC/AUC Lab**: slide the decision threshold (0–100) to dynamically recompute TP, FP, TN, FN, Precision, Recall, F1, FPR, exact **trapezoidal AUC**, and INR fraud saved vs friction cost.
- **Investigation Workflow & Audit Logs**: review, approve, block, or escalate flagged transactions with full SQLite persistence and CSV export.

## Quick Start
```bash
start.bat
# Or: python -m app.server --port 8104
```
Open **http://127.0.0.1:8104**.

## REST API
| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Health check |
| GET | `/api/dashboard` | Executive KPIs, fraud trends & queue summary |
| GET | `/api/presets` | One-click attack simulation scenarios |
| GET / POST | `/api/transactions` | List or submit & score transactions |
| GET / DELETE | `/api/transactions/<id>` | Inspect or remove a transaction |
| POST | `/api/transactions/<id>/review` | Analyst Approve/Block/Escalate decision |
| POST | `/api/score` | Dry-run anomaly scorer |
| GET | `/api/customers` | Customer geo/spend baseline profiles |
| GET | `/api/evaluate?threshold=` | Dynamic confusion matrix, ROC points & AUC |
| GET | `/api/export/csv` | Formula-safe CSV export |

## Running Tests
```bash
python -m unittest discover -s tests -v
```

## License
MIT License — see `LICENSE`.
