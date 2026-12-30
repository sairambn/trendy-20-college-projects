# FoodGuard Fresh — Cold-Chain Q₁₀ Spoilage Predictor & Menu Engineering POS

> **Final-Year College Project (FoodTech / IoT / Hospitality)** · Zero external pip/CDN dependencies · Runs 100% offline · Default port `8120`

## Overview
Predicts remaining shelf life under temperature/humidity excursions using the **Q₁₀ Arrhenius kinetic decay model**, paired with a **Kasavana–Smith Menu Engineering Matrix** (`STAR`, `PUZZLE`, `PLOWHORSE`, `DOG`) to maximize kitchen margin and cut waste.

## Quick Start
```bash
start.bat
# Or manually (Python 3.10+)
python -m app.server --port 8120
```
Open **http://127.0.0.1:8120**.

## Testing (Unit + Live HTTP Integration)
```bash
python -m unittest discover -s tests -v
```

## Documentation
- `PROJECT_REPORT.md` — Complete university report + 15 Viva Q&As
- `MONETIZATION.md` — Project Centre pricing & pitch playbook
