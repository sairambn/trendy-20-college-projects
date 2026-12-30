# DisasterAlert Net — Multi-Hazard Risk Mapping & Dijkstra Evacuation Router

> **Final-Year College Project (GeoAI / Graph Algorithms)** · Zero external pip/CDN dependencies · Runs 100% offline · Default port `8117`

## Overview
Composite multi-hazard risk index (Flood 45%, Cyclone 30%, Seismic 25%) and **Dijkstra shortest safe-path evacuation router** dynamically avoiding compromised hazard corridors on an interactive SVG network map.

## Quick Start
```bash
start.bat
# Or manually (Python 3.10+)
python -m app.server --port 8117
```
Open **http://127.0.0.1:8117**.

## Testing (Unit + Live HTTP Integration)
```bash
python -m unittest discover -s tests -v
```

## Documentation
- `PROJECT_REPORT.md` — Complete university report + 15 Viva Q&As
- `MONETIZATION.md` — Project Centre pricing & pitch playbook
