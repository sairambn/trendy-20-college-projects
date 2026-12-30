# HireFair ATS — Responsible AI Bias Audit & Inclusive JD Checker

> **Final-Year College Project (HRTech / Responsible AI)** · Zero external pip/CDN dependencies · Runs 100% offline · Default port `8119`

## Overview
Audits hiring fairness using the **EEOC 4/5ths (80%) disparate-impact rule** and scans job descriptions for coded/exclusionary phrasing (`ninja`, `rockstar`, `young and energetic`, `manpower`) with inclusive replacements.

## Quick Start
```bash
start.bat
# Or manually (Python 3.10+)
python -m app.server --port 8119
```
Open **http://127.0.0.1:8119**.

## Testing (Unit + Live HTTP Integration)
```bash
python -m unittest discover -s tests -v
```

## Documentation
- `PROJECT_REPORT.md` — Complete university report + 15 Viva Q&As
- `MONETIZATION.md` — Project Centre pricing & pitch playbook
