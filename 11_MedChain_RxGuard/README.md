# MedChain RxGuard — Drug–Drug Interaction Graph & Prescription Safety System

> **Final-Year College Project (HealthTech / Knowledge Graph)** · Zero pip/CDN deps · Port `8111`

Models prescribed medications as nodes and pharmacological interactions as severity-weighted edges, flagging **DDI pairs**, **allergy cross-reactivity**, **renal eGFR contraindications (`metformin`)**, and **Beers Criteria geriatric cautions**, with an interactive SVG network graph and printable safe prescription slip.

## Quick Start & Testing
`start.bat` or `python -m app.server --port 8111` · `python -m unittest discover -s tests -v`
