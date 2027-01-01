# Trendy 20 Final-Year College Projects — Project Centre Showcase

[![CI — Verify All 20 Projects](https://github.com/sairambn/trendy-20-college-projects/actions/workflows/ci.yml/badge.svg)](https://github.com/sairambn/trendy-20-college-projects/actions/workflows/ci.yml)
[![Live Showcase — Vercel](https://img.shields.io/badge/Live%20Demo-Vercel-000000?logo=vercel&logoColor=white)](https://trendy-20-college-projects.vercel.app)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero%20External-16A34A)](#why-this-portfolio-stands-out)
[![License: MIT](https://img.shields.io/badge/License-MIT-F59E0B)](#license)

A commercial-grade, viva-ready portfolio of **20 final-year college projects** spanning AI/ML, Cybersecurity, HealthTech, FinTech, Blockchain, AgriTech, CleanTech, Smart City, IoT, LegalTech, EdTech, Supply Chain, GenAI, Responsible AI, and FoodTech — engineered to run **100% offline with zero external dependencies**.

> **Explore all 20 interactive demos live in your browser:** [trendy-20-college-projects.vercel.app](https://trendy-20-college-projects.vercel.app)

---

## Portfolio Quality Scorecard

| Milestone | Status | Details |
|---|---|---|
| **Live In-Browser Demos** | **20 / 20** | Every algorithm runs interactively on the [Vercel Showcase Portal](https://trendy-20-college-projects.vercel.app) |
| **Full-Stack Persistence & Reporting** | **20 / 20** | SQLite DB + CRUD APIs + Formula-Safe CSV Export + Printable `@media print` Report |
| **QA & Security Hardening** | **200 / 200 Checks** | Security headers (`nosniff`, `SAMEORIGIN`, `Referrer-Policy`), path-traversal guards, CSV injection protection & automated tests |
| **Linux CI Verification** | **Green Linux CI** | Python 3.12 unit + live HTTP tests across all 20 apps and Node 22 JS syntax check across all 21 frontends |

---

## Why This Portfolio Stands Out (₹9,000 – ₹18,000 Each)

- **Zero broken installs on viva day:** Built purely on the Python 3.10+ standard library (`http.server` + `sqlite3`) with bespoke offline HTML/CSS/SVG/Canvas UIs. No `pip install`, no `npm install`, no CDN failures, and no expired API keys.
- **Real algorithms & domain math — not generic CRUD:** NEWS2 + XAI log-odds attribution, IDN Homograph + Levenshtein + Shannon Entropy, Gaussian Naive Bayes + FAO ET0, Haversine + MAD Z-Score + ROC/AUC, TF-IDF + Cosine Similarity, SHA-256 Merkle PoW Blockchain, 24h Battery SoC + NPV/IRR, GHG Scope 1–3, Nearest-Neighbor + 2-opt TSP, Webster's Traffic Formula, DDI Severity Graph, SuperMemo-2 + BKT, EOQ + ABC-XYZ, Logistic Churn + NRR/GRR, OWASP SAST + CVSS 3.1, Dijkstra Evacuation, ROUGE-1 + Groundedness, EEOC 4/5ths Fairness, and Q₁₀ Arrhenius Spoilage.
- **Complete turnkey package in every folder:** `app/` (`engine.py`, `db.py`, `server.py`), `static/` (`index.html`, `styles.css`, `app.js`), `tests/test_app.py`, `start.bat`, `run.sh`, `Dockerfile`, `requirements.txt`, `.env.example`, `LICENSE`, `README.md`, `PROJECT_REPORT.md` (+ 15 Viva Q&As), and `MONETIZATION.md`.

---

## Commercial & Launch Resources

| Resource | Purpose |
|---|---|
| [`PORTFOLIO_CATALOG.md`](PORTFOLIO_CATALOG.md) | Master pricing sheet, target departments, upsell bundles, and wow moments (₹2.19L–₹3.08L base portfolio value) |
| [`SALES_PLAYBOOK.md`](SALES_PLAYBOOK.md) | 3-tier packaging (Basic / Standard / Premium), WhatsApp/Instagram DM pitch template, and top 5 objection handlers |
| [`start_menu.bat`](start_menu.bat) / [`launch_menu.py`](launch_menu.py) | Interactive one-click launcher menu for all 20 apps and the local showcase hub |
| [`start_hub.bat`](start_hub.bat) | Direct launcher for the local Master Showcase Portal on `http://127.0.0.1:8100` |
| [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | Automated GitHub Actions workflow testing all 20 Python backends and 21 JS frontends |

---

## Quick Launch

### 1. Interactive Launcher Menu (Recommended)
Double-click **`start_menu.bat`** on Windows, or run:
```bash
python launch_menu.py
```
Pick any project number `01`–`20` (or `00` for the Showcase Hub) to launch it and auto-open your browser.

### 2. Master Showcase Hub (Local Mirror of Vercel Site)
Double-click **`start_hub.bat`**, or run:
```bash
python -m http.server 8100 --directory public
```
Open **http://127.0.0.1:8100**.

### 3. Run Any Individual Project
```bash
cd 08_CarbonTrack_ESG
python -m app.server --port 8108
```
On Windows, simply double-click `start.bat` inside any project folder. On Linux/macOS, run `./run.sh`.

### 4. Run Tests Inside Any Project
```bash
cd 08_CarbonTrack_ESG
python -m unittest discover -s tests -v
```

---

## Complete 20-Project Catalog

| # | Project Folder | Niche | Port | Price Tier | Core Algorithm |
|---|---|---|---|---|---|
| 01 | [`01_NeuroTriage_AI`](01_NeuroTriage_AI/README.md) | HealthTech / XAI | 8101 | ₹14k–₹18k | NEWS2 + ESI 1–5 + XAI Attribution |
| 02 | [`02_PhishGuard_XAI`](02_PhishGuard_XAI/README.md) | Cybersecurity / XAI | 8102 | ₹12k–₹16k | Homograph + Levenshtein + Entropy + MITRE |
| 03 | [`03_AgriSense_SmartFarm`](03_AgriSense_SmartFarm/README.md) | AgriTech / AI-ML | 8103 | ₹10k–₹15k | Gaussian Naive Bayes + NPK + FAO ET0 |
| 04 | [`04_FinShield_FraudAI`](04_FinShield_FraudAI/README.md) | FinTech / DS | 8104 | ₹14k–₹18k | MAD Z-Score + Haversine + ROC/AUC |
| 05 | [`05_ResumeLens_NLP`](05_ResumeLens_NLP/README.md) | NLP / CareerTech | 8105 | ₹9k–₹14k | TF-IDF + Cosine + 140+ Skills + STAR |
| 06 | [`06_ChainCert_Verify`](06_ChainCert_Verify/README.md) | Blockchain / EdTech | 8106 | ₹12k–₹18k | SHA-256 Chain + Merkle + PoW + QR |
| 07 | [`07_GridPulse_SolarAI`](07_GridPulse_SolarAI/README.md) | CleanTech / Energy | 8107 | ₹10k–₹15k | 24h Battery Dispatch + 25y NPV/IRR |
| 08 | [`08_CarbonTrack_ESG`](08_CarbonTrack_ESG/README.md) | ClimateTech / ESG | 8108 | ₹10k–₹15k | GHG Scope 1–3 + Net-Zero Pathway |
| 09 | [`09_RouteOpt_SmartCity`](09_RouteOpt_SmartCity/README.md) | Smart City / TSP | 8109 | ₹10k–₹15k | Nearest-Neighbor + 2-opt TSP Solver |
| 10 | [`10_TrafficFlow_Signal`](10_TrafficFlow_Signal/README.md) | IoT / Smart City | 8110 | ₹10k–₹15k | Webster's Cycle Formula + Canvas Sim |
| 11 | [`11_MedChain_RxGuard`](11_MedChain_RxGuard/README.md) | HealthTech / Graph | 8111 | ₹12k–₹16k | DDI Severity Graph + Renal/Beers Guard |
| 12 | [`12_LegalMind_ClauseAI`](12_LegalMind_ClauseAI/README.md) | LegalTech / NLP | 8112 | ₹9k–₹14k | Clause Risk Auditor + NDA/MSA Templates |
| 13 | [`13_LearnLoop_SM2`](13_LearnLoop_SM2/README.md) | EdTech / Cognitive AI | 8113 | ₹9k–₹14k | SuperMemo-2 + Bayesian Knowledge Tracing |
| 14 | [`14_StockIQ_Forecast`](14_StockIQ_Forecast/README.md) | Supply Chain / OR | 8114 | ₹9k–₹14k | EOQ + Safety Stock + ABC-XYZ + Smoothing |
| 15 | [`15_ChurnRadar_B2B`](15_ChurnRadar_B2B/README.md) | SaaS / Data Science | 8115 | ₹10k–₹15k | Churn Logistic + NRR/GRR + Cohorts |
| 16 | [`16_CyberAudit_OWASP`](16_CyberAudit_OWASP/README.md) | Cyber / DevSecOps | 8116 | ₹12k–₹16k | Static SAST + Entropy + FIRST CVSS 3.1 |
| 17 | [`17_DisasterAlert_Net`](17_DisasterAlert_Net/README.md) | GeoAI / Graphs | 8117 | ₹12k–₹16k | Multi-Hazard Index + Dijkstra Safe Path |
| 18 | [`18_PromptBench_LLM`](18_PromptBench_LLM/README.md) | GenAI / LLM Ops | 8118 | ₹12k–₹17k | ROUGE-1 F1 + Groundedness + Cost Profiler |
| 19 | [`19_HireFair_ATS`](19_HireFair_ATS/README.md) | Responsible AI / HR | 8119 | ₹10k–₹15k | EEOC 4/5ths Ratio + Inclusive JD Linter |
| 20 | [`20_FoodGuard_Fresh`](20_FoodGuard_Fresh/README.md) | FoodTech / IoT | 8120 | ₹10k–₹15k | Q₁₀ Spoilage Decay + Menu Engineering |

---

## License

**MIT License** — free to customize, sell, and deploy for academic & Project Centre use. Each project folder ships with its own `LICENSE` file.
