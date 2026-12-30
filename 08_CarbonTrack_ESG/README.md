# CarbonTrack ESG — GHG Protocol Scope 1–3 Accounting & Net-Zero Planner

> **Final-Year College Project (ClimateTech / ESG / Sustainability)** · Zero pip/CDN deps · Port `8108`

## Overview
**CarbonTrack ESG** tracks corporate **Scope 1 (direct fuel/refrigerant)**, **Scope 2 (purchased electricity/cooling)**, and **Scope 3 (flights, commute, cloud, freight, waste)** emissions using DEFRA/EPA/CEA reference factors, computes ESG intensity scores, and models interactive **2026–2040 Net-Zero Abatement Pathways**.

## Quick Start & API
`start.bat` or `python -m app.server --port 8108` → http://127.0.0.1:8108  
API: `GET /api/health`, `/api/factors`, `/api/dashboard`, `/api/export/csv` · `POST /api/entries`, `/api/plan` · `DELETE /api/entries/<id>`.

## Testing
`python -m unittest discover -s tests -v`
