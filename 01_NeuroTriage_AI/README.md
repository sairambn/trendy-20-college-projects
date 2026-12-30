# NeuroTriage AI — Explainable Emergency Triage & Early Deterioration Predictor

> **Final-Year Capstone / HealthTech AI-ML Project**  
> **Departments:** B.Tech CSE · AI & DS · Data Science · MCA  
> **Stack:** Pure Python 3 Standard Library · SQLite (WAL) · Vanilla HTML/CSS/SVG SPA  
> **Dependencies:** **Zero external `pip` packages · Zero external CDNs · 100% offline-ready**

---

## Overview

**NeuroTriage AI** is an explainable clinical decision-support system for hospital Emergency Departments (EDs). It fuses the internationally validated **NEWS2 (National Early Warning Score 2)** physiological scoring protocol, a **negation-aware chief-complaint red-flag NLP matcher**, a **hybrid ESI Level 1–5 triage classifier**, and an **Explainable AI (XAI) additive log-odds waterfall engine** into a fast, zero-dependency, offline web command center.

Unlike "black-box" risk predictors, every score produced by NeuroTriage AI displays **exact signed feature attributions**, a **plain-English clinical justification**, **prioritized immediate bedside actions**, and a **human-in-the-loop clinician override audit trail**.

---

## Key Features

- **NEWS2 Clinical Scoring (Scale 1 & COPD Scale 2):** Full Royal College of Physicians (2017) scoring across respiration rate, SpO₂ (with hypercapnic Scale 2 toggle targeting 88–92%), supplemental oxygen, systolic BP, heart rate, temperature, and consciousness (`ACVPU`), including the single-parameter-`3` urgent-review rule.
- **Negation-Aware Red-Flag NLP Matcher:** Clause-bounded regex lexicon covering cardiac/ACS, stroke/FAST, anaphylaxis/airway compromise, sepsis/shock, severe dyspnea, major trauma/hemorrhage, acute neurological emergencies, acute abdomen, and low-acuity presentations — safely ignoring negated terms like *"no chest pain"* or *"denies dyspnea"*.
- **Hybrid ESI Level 1–5 Classifier:** Combines physiological acuity, red-flag NLP severity, age frailty risk, comorbidity burden, pain score, and calibrated deterioration probability to assign ESI-1 (`Immediate`) through ESI-5 (`< 120 min`).
- **Explainable AI (XAI) Waterfall Engine:** Computes exact additive log-odds contributions (`b₀ = -2.65` baseline intercept → `z = b₀ + Σφᵢ` → logistic sigmoid `P = 1 / (1 + e⁻ᶻ)`), accompanied by an exponential hazard comparison transform (`1 - exp(-e^(z-0.85))`), rendered as a live inline **SVG waterfall chart**.
- **Longitudinal Vitals & Override Governance:** Tracks multi-point vitals history with **SVG sparklines** per parameter (`NEWS2`, `SpO₂`, `HR`, `SBP`, `RR`, `Temp`) and an immutable **clinician override audit log** stored in SQLite.
- **Cohort Validation & Confusion Analytics:** Real-time **5×5 ESI Confusion Matrix**, binary High-Acuity (`ESI 1–2` vs `3–5`) metrics (**sensitivity, specificity, PPV, NPV, F1**), **under-triage / over-triage rates**, **macro-F1**, and **quadratic weighted Cohen's Kappa (`κ`)**.
- **Clinical Utility & Safety:** Printable report layout (`@media print`), RFC-4180 CSV export with spreadsheet formula-injection protection, XSS-escaped DOM rendering, strict path-traversal guards, and 5 one-click demo presets (*Septic Shock*, *Acute MI*, *Acute Stroke FAST*, *COPD Exacerbation*, *Stable URI*).

---

## Architecture

```
Browser (Crisp Clinical SPA — static/index.html, styles.css, app.js)
   │  REST JSON / Inline SVGs (No CDNs, No External Chart Libraries)
   ▼
Python ThreadingHTTPServer (app/server.py — Port 8101)
   ├── Clinical & XAI Engine (app/engine.py — NEWS2, NLP, ESI, XAI, Metrics)
   └── SQLite Persistence Layer (app/db.py — data/neurotriage.db, WAL mode)
         ├── patients          (demographics, latest assessment, effective ESI)
         ├── vitals_history    (longitudinal readings & NEWS2 timeline)
         └── override_audit    (immutable clinician override log)
```

---

## Project Structure

```text
01_NeuroTriage_AI/
├── app/
│   ├── __init__.py          # Package metadata & version
│   ├── engine.py            # NEWS2, NLP red-flags, ESI 1–5, XAI & metrics
│   ├── db.py                # SQLite schema, 12 seeded cases, CRUD & CSV export
│   └── server.py            # ThreadingHTTPServer + static & REST API router
├── static/
│   ├── index.html           # 4-tab clinical SPA + patient detail modal
│   ├── styles.css           # Crisp clinical light theme + @media print CSS
│   └── app.js               # Live predictor, queue filters & inline SVG charts
├── tests/
│   └── test_app.py          # 13 unit & live HTTP integration tests
├── start.bat                # Windows double-click launcher
├── run.sh                   # Linux/macOS launcher
├── Dockerfile               # Container deployment (python:3.12-slim)
├── requirements.txt         # Zero external dependencies note
├── .env.example             # Sample host/port configuration
├── .gitignore
├── LICENSE                  # MIT License
├── README.md                # This file
├── PROJECT_REPORT.md        # Full university submission report + 15 Viva Q&As
└── MONETIZATION.md          # Project Centre selling & pitching guide
```

---

## Quick Start

### Option 1: Windows One-Click
Double-click **`start.bat`**. It launches the server on `http://127.0.0.1:8101` and opens your default browser automatically.

### Option 2: Command Line (Windows / Linux / macOS)
```bash
python app/server.py --port 8101
```
Open **http://127.0.0.1:8101** in any modern browser. The SQLite database (`data/neurotriage.db`) is auto-created and seeded with **12 diverse patient cases across ESI 1–5** (33 vitals readings + 2 audited clinician overrides) on first boot.

### Option 3: Docker
```bash
docker build -t neurotriage-ai .
docker run -p 8101:8101 -v neurotriage_data:/app/data neurotriage-ai
```

### Run Automated Tests
```bash
python -m unittest discover -s tests -v
```
Expected result: **`Ran 13 tests ... OK`**.

---

## REST API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service status, version, and database path |
| `GET` | `/api/presets` | Sample demo cases, comorbidities, and ESI metadata |
| `GET` | `/api/dashboard` | KPI summary, ESI distribution, alerts, recent overrides |
| `GET` | `/api/patients` | Filtered/sorted queue (`?esi=`, `?status=`, `?search=`, `?sort=`) |
| `POST` | `/api/patients` | Admit new patient; computes NEWS2/ESI/XAI & stores initial vitals |
| `GET` | `/api/patients/<id>` | Full patient record + vitals history + override audit + XAI |
| `PUT` | `/api/patients/<id>` | Update metadata, status, zone, complaint, or vitals |
| `DELETE` | `/api/patients/<id>` | Delete patient (cascades vitals & override logs) |
| `POST` | `/api/patients/<id>/vitals` | Append new vitals reading & recompute deterioration risk |
| `POST` | `/api/patients/<id>/override` | Record audited clinician ESI override |
| `POST` | `/api/predict` | Stateless live NEWS2 + ESI + XAI calculation |
| `GET` | `/api/metrics` | 5×5 confusion matrix, sensitivity, specificity, F1, weighted κ |
| `GET` | `/api/export/csv` | Download RFC-4180 CSV queue export (formula-safe) |

---

## 3-Minute Presentation Demo Walkthrough

1. **Live Triage Queue:** Show the auto-prioritized queue (`ESI-1 → ESI-5`), critical alert strip, tabular monospace vitals, and inline NEWS2 trend sparklines. Filter by `ESI-1` or search `"septic"`.
2. **New Patient Live Predictor:** Click **"Septic Shock Case"** → point out instant `ESI-1`, `NEWS2` radial gauge, and the **XAI Waterfall SVG chart** turning red. Then click **"Stable URI"** → highlight negated red flags (*"Excluded: chest pain, dyspnea"*) dropping risk below 5%.
3. **COPD Scale 2 Showcase:** Click **"COPD Exacerbation"** and toggle **"COPD / Hypercapnic Scale 2"** OFF vs ON — watch `SpO₂ 90%` flip live from **+3 points (Scale 1)** to **0 points (Scale 2 target 88–92%)**. That single moment impresses medical/CSE examiners every time.
4. **Patient Detail & Human-in-the-Loop Override:** Open *Arjun Subramanian* or *Priya Venkatesh*, inspect longitudinal SVG vitals sparklines, log a worsening vitals reading, and submit an audited clinician override.
5. **Analytics & Validation:** Switch to the **Analytics & Validation** tab to display **75.0% exact accuracy, 100.0% within-1 ESI accuracy, 0% under-triage, 100% high-acuity sensitivity, and κ = 0.922**.
6. **Print / CSV Export:** Click **Print** to demonstrate the clean clinical summary sheet and **CSV** for hospital handoff export.

---

## Academic Disclaimer

NeuroTriage AI is an **academic decision-support prototype** developed strictly for education, demonstration, and research purposes. It is **not** a certified medical device and must not replace qualified clinical judgment or validated hospital EHR protocols.

## License

MIT License — see [LICENSE](LICENSE).
