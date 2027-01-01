# MedChain RxGuard — Drug Interaction Graph & Prescription Safety Checker

> **Final-Year Capstone / HealthTech & Graph Algorithms Project**  
> **Departments:** B.Tech CSE · AI & DS · Bioinformatics · Pharmacy / HealthTech · MCA  
> **Stack:** Pure Python 3.10+ Standard Library · SQLite (`data/medchain.db`) · Offline HTML/CSS/SVG UI  
> **Dependencies:** **Zero external `pip` packages · Zero CDNs · 100% offline-ready · Default Port `8111`**

---

## Overview

**MedChain RxGuard** is an offline clinical pharmacy safety auditor that detects **drug-drug interactions (DDIs)**, **cross-class patient allergy conflicts**, **renal dosing contraindications**, and **geriatric Beers Criteria cautions**. It builds a live **SVG interaction graph** highlighting conflicting drug pairs by severity and computes an aggregate prescription safety score (`0–100`) and status (`SAFE`, `CAUTION`, `HIGH_RISK`, `UNSAFE`).

---

## Key Features

- **26-Drug Pharmacological Knowledge Base (`app/engine.py`):** Maps common medications (anticoagulants, NSAIDs, antiplatelets, biguanides, sulfonylureas, ACEi/ARBs, statins, macrolides, penicillins, fluoroquinolones, SSRIs, opioids, benzodiazepines, PPIs, analgesics) to therapeutic classes.
- **14 Pairwise DDI Rules with Severity Graph:** Evaluates all `O(n²)` medication pairs across four tiers — `CONTRAINDICATED` (`-45` pts), `MAJOR` (`-28` pts), `MODERATE` (`-14` pts), and `MINOR` (`-5` pts) — emitting graph `edges` with clinical rationale (e.g., *warfarin + aspirin*, *simvastatin + clarithromycin*, *clopidogrel + omeprazole*).
- **Allergy Cross-Reactivity Guard:** Checks direct drug matches, drug-class matches, and cross-sensitivity maps (`penicillin → amoxicillin`, `nsaid → aspirin/ibuprofen/naproxen/diclofenac`, `sulfa → glimepiride`).
- **Renal & Geriatric Safety Checks:** Flags `metformin` when `eGFR < 30 mL/min` (`CONTRAINDICATED` lactic acidosis risk) and triggers **Beers Criteria** cautions for patients aged `≥ 65` prescribed `alprazolam`, `tramadol`, or `diclofenac`.
- **Persistent Prescription Audit Log:** Auto-seeds **4 realistic clinical cases** (*Ramesh Kumar*, *Priya Nair*, *Arjun Patel*, *Sneha Rao*) in SQLite (`data/medchain.db`).
- **Security & Export Ready:** Formula-safe CSV export (`medchain_rx.csv`), security headers (`nosniff`, `SAMEORIGIN`, `Referrer-Policy`), invalid-JSON guard, and path-traversal protection.

---

## REST API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service health check (`{"status": "ok", "service": "MedChain RxGuard"}`) |
| `GET` | `/api/drugs` | Returns sorted list of all 26 supported medication names |
| `GET` | `/api/prescriptions` | Lists all saved prescription audits (most recent first) |
| `GET` | `/api/export/csv` | Downloads formula-safe CSV export (`medchain_rx.csv`) |
| `POST` | `/api/check` | Stateless safety check (`drugs`, `allergies`, `age`, `egfr`) returning nodes, edges, alerts & score |
| `POST` | `/api/prescriptions` | Evaluates and saves a prescription audit (`patient`, `age`, `egfr`, `drugs`, `allergies`) |
| `DELETE` | `/api/prescriptions/<id>` | Deletes a saved prescription audit by ID (`400` on invalid ID, `404` if missing) |

---

## Folder Structure

```text
11_MedChain_RxGuard/
├── app/
│   ├── __init__.py          # Package marker
│   ├── engine.py            # DRUG_CLASSES, INTERACTIONS, ALLERGY_CROSS & check_prescription()
│   ├── db.py                # SQLite persistence (data/medchain.db) + 4 seeded prescriptions
│   └── server.py            # ThreadingHTTPServer, REST router, CSV export & security headers
├── static/
│   ├── index.html           # RxGuard checker & audit history UI
│   ├── styles.css           # Clean styling + print layout
│   └── app.js               # Live SVG interaction graph & prescription form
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
Double-click **`start.bat`** to start the server on `http://127.0.0.1:8111` and open your browser.

### Option 2: Manual CLI
```bash
python -m app.server --port 8111
```
Open **http://127.0.0.1:8111**.

---

## Testing

```bash
python -m unittest discover -s tests -v
```
