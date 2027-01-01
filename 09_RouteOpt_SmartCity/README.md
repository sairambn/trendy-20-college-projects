# RouteOpt SmartCity — 2-opt TSP Dispatch Optimizer

> **Final-Year Capstone / Smart City & Operations Research Project**  
> **Departments:** B.Tech CSE · IT · AI & DS · Civil / Urban Planning · Operations MBA  
> **Stack:** Pure Python 3.10+ Standard Library · SQLite (`data/routeopt.db`) · Offline HTML/CSS/SVG UI  
> **Dependencies:** **Zero external `pip` packages · Zero CDNs · 100% offline-ready · Default Port `8109`**

---

## Overview

**RouteOpt SmartCity** is an interactive smart-waste and last-mile fleet dispatch optimizer powered by the **Nearest-Neighbor construction heuristic** followed by **2-opt local search** for the Traveling Salesperson Problem (TSP). It compares naive dispatch order against optimized routing on an interactive SVG city grid, quantifying distance saved, diesel savings, INR cost reductions, CO₂ avoided, and total vehicle payload.

---

## Key Features

- **Hybrid TSP Solver (`app/engine.py`):**
  - `euclid_km()` computes scaled Euclidean edge distances (`scale_km = 0.25 km` per grid unit).
  - `solve_nearest_neighbor()` builds a fast greedy closed tour starting and ending at the depot (`node 0`).
  - `solve_two_opt()` iteratively reverses sub-tours (up to `max_iters = 80`) to eliminate crossing edges and reports exact 2-opt swap count.
- **Fleet Economics & Emissions KPIs (`optimize_dispatch()`):** Compares naive, Nearest-Neighbor, and 2-opt distances; calculates `saved_km`, `savings_pct`, `fuel_saved_l` (default `6.5 km/L`), `cost_saved_inr` (default `₹94/L`), `co2_saved_kg` (`2.68 kg/L`), `total_load_kg`, and `est_time_min` (`28 km/h` average speed + `4.5 min` per stop).
- **Ordered Route Manifest:** Outputs the full optimized stop sequence starting and returning to *Central Depot*.
- **Persistent City Grid:** Auto-seeds **11 realistic Chennai-themed nodes** (`Central Depot` + 10 collection bins across Anna Nagar, Velachery, T. Nagar, Adyar, Guindy, Egmore, Sholinganallur, Mylapore, Tambaram, and Porur). Coordinates are safely clamped to `[4, 96]` and the depot is protected from deletion.
- **Security & Export Ready:** Formula-safe CSV export (`routeopt_stops.csv`), safe JSON error handling, security headers (`nosniff`, `SAMEORIGIN`, `Referrer-Policy`), and path-traversal protection.

---

## REST API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service health check (`{"status": "ok", "service": "RouteOpt SmartCity"}`) |
| `GET` | `/api/stops` | Lists all persisted depot and collection bin stops |
| `GET` | `/api/optimize` | Runs Nearest-Neighbor + 2-opt TSP and returns route orders, KPIs, swaps & manifest |
| `GET` | `/api/export/csv` | Downloads formula-safe CSV export (`routeopt_stops.csv`) |
| `POST` | `/api/stops` | Adds a new collection bin (`name`, `x`, `y`, `demand_kg`) |
| `DELETE` | `/api/stops/<id>` | Deletes a non-depot stop by ID (depot protected) |

---

## Folder Structure

```text
09_RouteOpt_SmartCity/
├── app/
│   ├── __init__.py          # Package marker
│   ├── engine.py            # euclid_km(), Nearest-Neighbor, 2-opt TSP & fleet savings
│   ├── db.py                # SQLite persistence (data/routeopt.db) + 11 seeded stops
│   └── server.py            # ThreadingHTTPServer, REST router, CSV export & security headers
├── static/
│   ├── index.html           # RouteOpt SVG city map & KPI dashboard
│   ├── styles.css           # Clean styling + print layout
│   └── app.js               # Interactive stop placement, route toggle & manifest view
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
Double-click **`start.bat`** to start the server on `http://127.0.0.1:8109` and open your browser.

### Option 2: Manual CLI
```bash
python -m app.server --port 8109
```
Open **http://127.0.0.1:8109**.

---

## Testing

```bash
python -m unittest discover -s tests -v
```
