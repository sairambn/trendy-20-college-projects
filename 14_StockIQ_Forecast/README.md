# StockIQ Forecast — EOQ & ABC-XYZ Inventory Optimizer

> **Final-Year Capstone / Supply Chain & Operations Research Project**  
> **Departments:** B.Tech CSE · Industrial Engineering · Supply Chain & Operations MBA  
> **Stack:** Pure Python 3.10+ Standard Library · SQLite (`data/stockiq.db`) · Offline HTML/CSS/SVG UI  
> **Dependencies:** **Zero external `pip` packages · Zero CDNs · 100% offline-ready · Default Port `8114`**

---

## Overview

**StockIQ Forecast** is an inventory optimization and demand-forecasting workbench built for warehouse and supply-chain planners. It combines classical **Economic Order Quantity (EOQ)**, **95%-service-level Safety Stock & Reorder Point (ROP)** calculations, **ABC-XYZ matrix classification**, and **single exponential smoothing forecasting** with live MAPE backtesting.

---

## Key Features

- **EOQ, Safety Stock & Reorder Point Engine (`analyze_sku()`):**
  - `EOQ = √(2 · D · S / H)` balancing ordering cost (`order_cost_inr`) and holding cost (`holding_cost_inr`).
  - `Safety Stock = 1.65 · σ_d · √L` targeting a **95% service level** (`z = 1.65`) where `σ_d = (D / 365) · demand_cv`.
  - `ROP = (D / 365) · L + Safety Stock`, `days_of_cover`, and automatic stock status: `REORDER_NOW`, `HEALTHY`, or `EXCESS`.
- **ABC-XYZ Inventory Matrix (`classify_abc_xyz()`):** Ranks SKUs by annual consumption value (`A`: top `70%` cumulative, `B`: `70–90%`, `C`: `>90%`) and demand variability CV (`X < 0.2`, `Y < 0.4`, `Z ≥ 0.4`), assigning matrix classes such as `AX`, `BY`, and `CZ`.
- **Exponential Smoothing Forecast (`exp_smoothing_forecast()`):** Runs configurable `α` smoothing over historical demand series, outputs fitted values, a 4-period forward forecast, and exact backtest **MAPE%**.
- **Persistent SKU Catalog:** Auto-seeds **6 industrial/electronics SKUs** (*Lithium Battery Pack*, *Solar Micro-Inverter*, *Smart IoT Sensor Node*, *USB-C Fast Cable*, *Thermal Label Roll*, *Edge AI Dev Board*) in SQLite (`data/stockiq.db`).
- **Security & Export Ready:** Formula-safe CSV export (`stockiq_skus.csv`), security headers (`nosniff`, `SAMEORIGIN`, `Referrer-Policy`), invalid-JSON guard, and path-traversal protection.

---

## REST API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service health check (`{"status": "ok", "service": "StockIQ Forecast"}`) |
| `GET` | `/api/skus` | Returns ABC-XYZ analyzed SKUs, `reorder_alerts` count, and `total_value_inr` |
| `GET` | `/api/export/csv` | Downloads formula-safe CSV export (`stockiq_skus.csv`) |
| `POST` | `/api/skus` | Inserts or updates a SKU (`code`, `name`, `annual_demand`, `unit_cost_inr`, optional costs/lead/CV) and returns refreshed analysis |
| `POST` | `/api/forecast` | Runs exponential smoothing (`history`: list of floats, `alpha`: float `0–1`, default `0.35`) |
| `DELETE` | `/api/skus/<code>` | Deletes a SKU by URL-decoded code (`400` on invalid code, `404` if missing) |

---

## Folder Structure

```text
14_StockIQ_Forecast/
├── app/
│   ├── __init__.py          # Package marker
│   ├── engine.py            # analyze_sku(), classify_abc_xyz() & exp_smoothing_forecast()
│   ├── db.py                # SQLite persistence (data/stockiq.db) + 6 seeded SKUs
│   └── server.py            # ThreadingHTTPServer, REST router, CSV export & security headers
├── static/
│   ├── index.html           # Inventory matrix & forecast UI
│   ├── styles.css           # Clean styling + print layout
│   └── app.js               # Live alpha slider, SVG forecast chart & SKU editor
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
Double-click **`start.bat`** to start the server on `http://127.0.0.1:8114` and open your browser.

### Option 2: Manual CLI
```bash
python -m app.server --port 8114
```
Open **http://127.0.0.1:8114**.

---

## Testing

```bash
python -m unittest discover -s tests -v
```
