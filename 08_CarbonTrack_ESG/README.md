# CarbonTrack ESG — GHG Protocol & Net-Zero Planner

> **Final-Year Capstone / ClimateTech & ESG Analytics Project**  
> **Departments:** B.Tech CSE · Data Science · Environmental Engineering · MBA Sustainability  
> **Stack:** Pure Python 3.10+ Standard Library · SQLite (`data/carbontrack.db`) · Offline HTML/CSS/SVG UI  
> **Dependencies:** **Zero external `pip` packages · Zero CDNs · 100% offline-ready · Default Port `8108`**

---

## Overview

**CarbonTrack ESG** is a corporate greenhouse gas (GHG) accounting and decarbonization planning workbench aligned with **GHG Protocol Scope 1, 2, and 3** categories. It converts operational activity logs into **tCO₂e** using 12 DEFRA/EPA/CEA India-aligned emission factors, computes ESG intensity scores and grades (`A+` through `D`), and models interactive **2026–2040 Net-Zero abatement pathways** with cost-per-ton estimates.

---

## Key Features

- **12 Emission Factors Across Scopes 1–3 (`app/engine.py`):**
  - *Scope 1:* Diesel Fleet Fuel (`2.68 kg/L`), Natural Gas Heating (`2.02 kg/m³`), HVAC Refrigerant Leak R410A (`2088.0 kg/kg`)
  - *Scope 2:* Grid Electricity (`0.82 kg/kWh`), District Cooling (`0.19 kg/kWh`)
  - *Scope 3:* Short-Haul & Long-Haul Business Flights (`0.255` / `0.195 kg/p-km`), Employee Car Commute (`0.171 kg/km`), Cloud Data Center Usage (`0.45 kg/kWh`), Road Freight (`0.105 kg/t-km`), Landfill Solid Waste (`0.58 kg/kg`), Paper & Packaging (`1.32 kg/kg`)
- **Automated ESG Intensity & Grading Engine:** Computes Scope 1/2/3 totals, intensity per employee (default `120`), intensity per ₹ crore revenue (default `25.0`), **tree-equivalent offset** (`total × 46`), and an ESG score (`15–98`) mapped to grades `A+`, `A`, `B`, `C`, `D` (with a Scope 3 disclosure bonus).
- **Interactive Net-Zero Abatement Planner:** Models 5 costed decarbonization levers (`solar_ppa`, `ev_fleet`, `remote_work`, `green_cloud`, `waste_divert`) with custom target years (default `2040`), linear abatement pathways from 2026 onward, residual tCO₂e, and estimated INR abatement cost.
- **Persistent SQLite Ledger:** Auto-creates and seeds **10 realistic `2026-Q2` activity entries** across *HQ Campus*, *Tech Park B*, *Sales Ops*, and *Warehouse West*.
- **Security & Export Ready:** Formula-safe RFC-4180 CSV download (`carbontrack_esg.csv`), security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy: same-origin`), static path-traversal guard, and printable report layout.

---

## REST API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service health check (`{"status": "ok", "service": "CarbonTrack ESG"}`) |
| `GET` | `/api/factors` | Returns all 12 `EMISSION_FACTORS` and 5 `ABATEMENT_LEVERS` |
| `GET` | `/api/dashboard` | Returns inventory `summary`, all SQLite `entries`, and default Net-Zero `plan` |
| `GET` | `/api/export/csv` | Downloads formula-safe CSV export (`carbontrack_esg.csv`) |
| `POST` | `/api/entries` | Adds a new emission entry (`facility`, `period`, `activity_key`, `quantity`) and computes `tco2e` |
| `POST` | `/api/plan` | Computes a custom Net-Zero pathway (`levers`: list of lever IDs, `target_year`: int) |
| `DELETE` | `/api/entries/<id>` | Deletes an emission entry by ID |

---

## Folder Structure

```text
08_CarbonTrack_ESG/
├── app/
│   ├── __init__.py          # Package marker
│   ├── engine.py            # Emission factors, summarize_inventory(), plan_net_zero()
│   ├── db.py                # SQLite persistence (data/carbontrack.db) + 10 seeded entries
│   └── server.py            # ThreadingHTTPServer, REST router, CSV export & security headers
├── static/
│   ├── index.html           # CarbonTrack ESG dashboard UI
│   ├── styles.css           # Clean styling + print layout
│   └── app.js               # Interactive charts, entry CRUD & Net-Zero lever planner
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
Double-click **`start.bat`** to start the server on `http://127.0.0.1:8108` and open your browser.

### Option 2: Manual CLI
```bash
python -m app.server --port 8108
```
Open **http://127.0.0.1:8108**.

---

## Testing

```bash
python -m unittest discover -s tests -v
```
