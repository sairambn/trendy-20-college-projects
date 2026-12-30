# GridPulse SolarAI — Smart Microgrid Load Balancing & Rooftop Solar ROI Studio

> **Final-Year College Project (CleanTech / Energy / ECE-CSE)** · Zero external pip/CDN dependencies · Runs 100% offline · Default port `8107`

## Overview
**GridPulse SolarAI** simulates 24-hour rooftop photovoltaic (PV) generation, lithium-ion battery State-of-Charge (SoC) arbitrage, evening peak shaving, net-metering economics, **25-year NPV / IRR / Payback**, and CO₂ emissions avoided across 8 Indian solar irradiance zones.

## Quick Start
```bash
start.bat
# Or: python -m app.server --port 8107
```
Open **http://127.0.0.1:8107**.

## REST API
| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Service status |
| GET | `/api/cities` | Peak Sun Hours (PSH) & ambient temp profiles |
| GET | `/api/dashboard` | Portfolio KPIs & saved proposals |
| GET / POST / DELETE | `/api/quotes` | Manage saved microgrid proposals |
| POST | `/api/simulate` | Run 24h dispatch + 25-year cashflow model |
| GET | `/api/export/csv` | Export proposals to CSV |

## Testing
```bash
python -m unittest discover -s tests -v
```
