# ChurnRadar B2B — SaaS Churn & Cohort Retention Analytics

> **Final-Year Capstone / SaaS FinTech & Data Science Project**  
> **Departments:** B.Tech CSE · Data Science · AI & DS · MBA Analytics  
> **Stack:** Pure Python 3.10+ Standard Library · SQLite (`data/churnradar.db`) · Offline HTML/CSS/SVG UI  
> **Dependencies:** **Zero external `pip` packages · Zero CDNs · 100% offline-ready · Default Port `8115`**

---

## Overview

**ChurnRadar B2B** is a subscription revenue analytics and customer-success command center for B2B SaaS teams. It scores each account with a **logistic churn propensity model**, quantifies **ARR-at-risk**, estimates portfolio **NRR / GRR**, displays a quarterly **cohort retention heatmap**, and maps every account to an actionable retention playbook.

---

## Key Features

- **Logistic Churn Propensity Engine (`score_account()`):** Computes log-odds `z = -2.2 + 0.045·usage_drop + 0.28·tickets - 0.26·(nps - 5) + 0.07·days_since_login + 0.95·failed_payments` and maps via sigmoid `1 / (1 + e⁻ᶻ)` to churn probability (`0–100%`) and `health_score` (`100 - risk`).
- **Risk Tiering & Automated CS Playbooks:**
  - `CRITICAL` (`≥ 70%`): *Exec sponsor call + billing rescue + 20% save credit*
  - `AT_RISK` (`42–69.9%`): *Schedule QBR + re-onboarding workshop*
  - `HEALTHY` (`< 42%`): *Offer annual expansion / referral invite*
- **SaaS Revenue Health Rollup (`saas_summary()`):** Aggregates `total_mrr_inr`, `arr_inr`, `at_risk_mrr_inr`, `arr_at_risk_inr`, `avg_health`, **Net Revenue Retention (`nrr_pct`)**, and **Gross Revenue Retention (`grr_pct`)**, sorting accounts highest-churn-risk first.
- **Quarterly Cohort Retention Heatmap:** Serves 2026-Q1 through 2026-Q4 retention series alongside **6 seeded B2B SaaS accounts** (*Apex FinTech*, *CloudMesh Labs*, *Nova Retail*, *Orbit Logistics*, *Zenith Health*, *Pulse Media*) persisted in SQLite (`data/churnradar.db`).
- **Security & Export Ready:** Formula-safe CSV export (`churnradar_accounts.csv`), security headers (`nosniff`, `SAMEORIGIN`, `Referrer-Policy`), invalid-JSON guard, and path-traversal protection.

---

## REST API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service health check (`{"status": "ok", "service": "ChurnRadar B2B"}`) |
| `GET` | `/api/dashboard` | Returns SaaS KPIs (`MRR`, `ARR`, `NRR`, `GRR`, `avg_health`), scored `accounts` & `cohorts` |
| `GET` | `/api/export/csv` | Downloads formula-safe CSV export (`churnradar_accounts.csv`) |
| `POST` | `/api/accounts` | Adds a new B2B account (`name`, `mrr_inr`, `usage_drop_pct`, `support_tickets_30d`, `nps`, `days_since_login`, `failed_payments`) and returns updated dashboard |
| `DELETE` | `/api/accounts/<id>` | Deletes a B2B account by ID (`400` on invalid ID, `404` if missing) |

---

## Folder Structure

```text
15_ChurnRadar_B2B/
├── app/
│   ├── __init__.py          # Package marker
│   ├── engine.py            # score_account() logistic churn & saas_summary() NRR/GRR
│   ├── db.py                # SQLite persistence (data/churnradar.db) + 6 accounts & cohorts
│   └── server.py            # ThreadingHTTPServer, REST router, CSV export & security headers
├── static/
│   ├── index.html           # Churn analytics & cohort heatmap UI
│   ├── styles.css           # Clean styling + print layout
│   └── app.js               # Risk scoring table, heatmap rendering & add-account form
├── tests/
│   └── test_app.py          # Automated unit & HTTP integration tests
├── start.bat                # Windows one-click launcher
├── run.sh                   # Linux/macOS launcher
├── Dockerfile               # Container deployment config
├── requirements.txt         # Zero external dependencies note
├── .env.example             # Sample host/port configuration
├── .gitignore
├── LICENSE                  # MIT License
├── README.md                # This file
├── PROJECT_REPORT.md        # Full academic project report + 15 Viva Q&As
└── MONETIZATION.md          # Commercial pricing & pitch guide
```

---

## Quick Start

### Option 1: Windows One-Click
Double-click **`start.bat`** to start the server on `http://127.0.0.1:8115` and open your browser.

### Option 2: Manual CLI
```bash
python -m app.server --port 8115
```
Open **http://127.0.0.1:8115**.

---

## Testing

```bash
python -m unittest discover -s tests -v
```
