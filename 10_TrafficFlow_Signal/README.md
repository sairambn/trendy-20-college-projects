# TrafficFlow Signal — Adaptive Smart Traffic Controller

> **Final-Year Capstone / IoT & Smart City Transportation Project**  
> **Departments:** B.Tech CSE · ECE · IoT · Civil / Transportation Engineering · AI & DS  
> **Stack:** Pure Python 3.10+ Standard Library · SQLite (`data/traffic.db`) · Offline HTML/CSS/Canvas UI  
> **Dependencies:** **Zero external `pip` packages · Zero CDNs · 100% offline-ready · Default Port `8110`**

---

## Overview

**TrafficFlow Signal** is an adaptive 4-way intersection controller modeled on **Webster's (1958) optimal signal timing formula**. Given North, South, East, and West vehicle arrival rates (`vph`), it computes optimal cycle length and proportional green splits, benchmarks adaptive performance against a fixed 90-second timer, estimates per-lane delay and queue lengths, and supports **emergency vehicle green-corridor preemption**.

---

## Key Features

- **Webster's (1958) Adaptive Cycle Solver (`app/engine.py`):**
  - Calculates critical phase saturation ratios `y_ns = max(N, S) / saturation_vph` and `y_ew = max(E, W) / saturation_vph` (default saturation flow `1800 vph`, lost time `4.0 s` per phase, total `L = 8.0 s`).
  - Computes optimal cycle `C0 = (1.5 * L + 5) / (1 - Y)` (clamped to `[40s, 140s]`) and splits effective green time proportionally across NS and EW phases.
- **Emergency Green-Corridor Preemption:** Passing `emergency_lane` (`N`/`S` or `E`/`W`) overrides timing to a priority `50s` green corridor / `10s` cross-phase (`68s` cycle) for instant ambulance or fire-engine clearance.
- **Fixed vs Adaptive Delay Benchmarking:** Uses Webster's two-term delay model (`d1 + d2`) to compare flow-weighted adaptive average delay against a fixed `90s` cycle (`41s` green), outputting `delay_reduction_pct` and per-lane `queue_veh`.
- **Live Canvas Intersection Simulator & Persistent Snapshots:** Visualizes queued and discharging vehicles across all 4 approaches and persists named traffic scenarios in SQLite — auto-seeded with **4 scenarios** (*Morning Rush (IT Corridor)*, *Evening Outbound Peak*, *Cross-Town Market Surge*, *Off-Peak Midday*).
- **Security & Export Ready:** Formula-safe CSV export (`traffic_snapshots.csv`), security headers (`nosniff`, `SAMEORIGIN`, `Referrer-Policy`), invalid-JSON guard, and path-traversal protection.

---

## REST API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service health check (`{"status": "ok", "service": "TrafficFlow Signal"}`) |
| `GET` | `/api/snapshots` | Lists the latest 20 saved intersection timing snapshots |
| `GET` | `/api/export/csv` | Downloads formula-safe CSV export (`traffic_snapshots.csv`) |
| `POST` | `/api/optimize` | Computes stateless Webster timing (`flows`: `{N,S,E,W}`, optional `emergency_lane`) |
| `POST` | `/api/snapshots` | Saves a named scenario snapshot (`scenario`, `flows`, optional `emergency_lane`) |
| `DELETE` | `/api/snapshots/<id>` | Deletes a saved snapshot by ID (`400` on invalid ID, `404` if missing) |

---

## Folder Structure

```text
10_TrafficFlow_Signal/
├── app/
│   ├── __init__.py          # Package marker
│   ├── engine.py            # compute_webster_timing(), delay & queue model, preemption
│   ├── db.py                # SQLite persistence (data/traffic.db) + 4 seeded scenarios
│   └── server.py            # ThreadingHTTPServer, REST router, CSV export & security headers
├── static/
│   ├── index.html           # 4-way adaptive controller UI
│   ├── styles.css           # Clean styling + print layout
│   └── app.js               # Live HTML5 Canvas vehicle sim & flow controls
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
Double-click **`start.bat`** to start the server on `http://127.0.0.1:8110` and open your browser.

### Option 2: Manual CLI
```bash
python -m app.server --port 8110
```
Open **http://127.0.0.1:8110**.

---

## Testing

```bash
python -m unittest discover -s tests -v
```
