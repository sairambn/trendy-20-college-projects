# LegalMind ClauseAI — Contract Risk Auditor

> **Final-Year Capstone / LegalTech & NLP Compliance Project**  
> **Departments:** B.Tech CSE · NLP · AI & DS · Law + Tech · MBA  
> **Stack:** Pure Python 3.10+ Standard Library · SQLite (`data/legalmind.db`) · Offline HTML/CSS UI  
> **Dependencies:** **Zero external `pip` packages · Zero CDNs · 100% offline-ready · Default Port `8112`**

---

## Overview

**LegalMind ClauseAI** is an offline contract redlining and compliance risk auditor built with rule-based NLP pattern matching. It scans NDAs, MSAs, and vendor agreements for high-risk clauses, extracts exact contextual excerpts, assigns a weighted **0–100 risk score** and grade (`LOW RISK`, `MODERATE`, `HIGH RISK`, `CRITICAL`), checks for missing standard protections, and includes ready-to-load **Mutual NDA** and **Balanced MSA** reference templates.

---

## Key Features

- **10 Weighted Clause Audit Rules (`app/engine.py`):**
  - *High Risk:* `UNCAPPED_LIABILITY` (`+28`), `IP_ASSIGNMENT` (`+24`), `BROAD_INDEMNITY` (`+22`), `NON_COMPETE` (`+20`)
  - *Medium Risk:* `AUTO_RENEWAL` (`+14`), `UNILATERAL_TERMINATION` (`+14`), `DATA_SHARING` (`+14`)
  - *Low Risk:* `MANDATORY_ARBITRATION` (`+8`), `PAYMENT_PENALTY` (`+8`)
  - *Positive Control:* `CONFIDENTIALITY` (`-6` risk credit)
- **Excerpt Extraction & Actionable Redlines:** Captures surrounding text snippets for each flagged clause alongside match counts and plain-English negotiation recommendations.
- **Missing-Protection Checklist:** Automatically verifies presence of *Confidentiality / NDA clause*, *Liability cap clause*, *Governing law & jurisdiction*, and *Termination notice clause*.
- **Built-In Safe Contract Templates:** Ships with `mutual_nda` and `balanced_msa` templates (India-law aligned) served from `/api/templates`.
- **Persistent Audit Archive:** Auto-seeds **2 contrasting contracts** in SQLite (`data/legalmind.db`) — *SaaS Vendor MSA (High Risk)* and *Freelance NDA (Balanced)*.
- **Security & Export Ready:** Formula-safe CSV export (`legalmind_audits.csv`), security headers (`nosniff`, `SAMEORIGIN`, `Referrer-Policy`), invalid-JSON guard, and path-traversal protection.

---

## REST API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service health check (`{"status": "ok", "service": "LegalMind ClauseAI"}`) |
| `GET` | `/api/audits` | Lists saved contract audits (id, title, risk_score, grade, created_at) |
| `GET` | `/api/templates` | Returns built-in `mutual_nda` and `balanced_msa` reference templates |
| `GET` | `/api/export/csv` | Downloads formula-safe CSV export (`legalmind_audits.csv`) |
| `POST` | `/api/analyze` | Stateless contract analysis (`text`) returning risk score, grade, findings & missing clauses |
| `POST` | `/api/audits` | Analyzes and persists a contract audit (`title`, `text`) in SQLite |
| `DELETE` | `/api/audits/<id>` | Deletes a saved contract audit by ID (`400` on invalid ID, `404` if missing) |

---

## Folder Structure

```text
12_LegalMind_ClauseAI/
├── app/
│   ├── __init__.py          # Package marker
│   ├── engine.py            # 10 clause RULES, TEMPLATES & analyze_contract()
│   ├── db.py                # SQLite persistence (data/legalmind.db) + 2 seeded contracts
│   └── server.py            # ThreadingHTTPServer, REST router, CSV export & security headers
├── static/
│   ├── index.html           # Contract auditor & archive UI
│   ├── styles.css           # Clean styling + print layout
│   └── app.js               # Live analyzer, template loader & risk badges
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
Double-click **`start.bat`** to start the server on `http://127.0.0.1:8112` and open your browser.

### Option 2: Manual CLI
```bash
python -m app.server --port 8112
```
Open **http://127.0.0.1:8112**.

---

## Testing

```bash
python -m unittest discover -s tests -v
```
