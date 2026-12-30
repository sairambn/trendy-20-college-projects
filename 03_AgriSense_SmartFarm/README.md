# AgriSense SmartFarm — Precision Agriculture Crop Recommendation, NPK Soil & Yield Predictor

![Python](https://img.shields.io/badge/Python-3.10%2B-2D6A4F?style=flat-square)
![Dependencies](https://img.shields.io/badge/External%20Deps-Zero-0EA5E9?style=flat-square)
![Database](https://img.shields.io/badge/Database-SQLite%203-D97706?style=flat-square)
![Offline](https://img.shields.io/badge/Mode-100%25%20Offline-2D6A4F?style=flat-square)

**AgriSense SmartFarm** is a complete, offline-ready, zero-dependency Precision Agriculture decision-support platform designed as a production-grade final-year capstone project for **B.Tech CSE, AI&DS, ECE, Agri-IT, and MCA** students.

It combines five real agronomic & machine learning algorithms implemented from scratch in pure Python 3 standard library with a bespoke organic-botanical single-page web dashboard powered by hand-crafted offline SVG charts.

---

## ✨ Key Features

1. **Gaussian Naive Bayes (GNB) Crop Classifier (`app/engine.py`)**
   - Embedded agronomic profiles for **16 major crops**: *Rice, Wheat, Maize, Cotton, Sugarcane, Chickpea, Groundnut, Banana, Mango, Coffee, Tomato, Potato, Onion, Soybean, Coconut, Millet*.
   - Evaluates **7 soil & climate features**: `N, P, K, temperature, humidity, pH, rainfall`.
   - Uses log-space Gaussian PDF likelihoods with **log-sum-exp softmax normalization** ($\sum p_i = 1.0$) to prevent numerical underflow.
   - Returns **Top 5 ranked crops** with confidence %, suitability radar breakdown, and one-click soil presets (*Alluvial Delta*, *Deccan Black Soil*, *Semi-Arid*, *Highland Laterite*, *Indo-Gangetic Loam*, *Coastal Sandy*).
2. **NPK Fertilizer Deficit & Commercial Bag Solver**
   - Computes exact nutrient deficits/surpluses (kg/ha) against target crop optimums.
   - Solves **DAP (18-46-0)** *first* to cover phosphorus, credits its 18% Nitrogen toward the N deficit, then calculates **Urea (46% N, 45 kg neem-coated bag)** and **MOP (60% K₂O, 50 kg bag)**.
   - Displays exact bag counts, costs per hectare/acre (INR), diverging deficit/surplus SVG bar chart, and a 3-stage split application schedule.
3. **Liebig's Law of the Minimum Yield & Profit Simulator**
   - Computes individual suitability scores for all 7 factors, identifies the **primary limiting factor**, and models expected yield (tonnes/ha), gross revenue, input cost, net profit, break-even yield, and ROI %.
4. **FAO-56 Hargreaves–Samani ET0 Irrigation Scheduler**
   - Computes extraterrestrial solar radiation ($R_a$) from latitude & day-of-year, daily reference evapotranspiration ($ET_0$), stage-adjusted crop evapotranspiration ($ET_c = K_c \cdot ET_0$), USDA SCS effective rainfall ($P_{eff}$), and net irrigation requirement in **liters/acre/day**.
   - Includes a 7-day rolling schedule and optional SQLite logging to farm history.
5. **Rule-Weighted Plant Disease Symptom Triage**
   - Maps crop + selected field symptoms (`yellowing`, `spots`, `wilting`, `powder`, `rust`, `curling`, `rot`, `blight`, `stunting`, `honeydew`) + humidity/temperature risk modifiers to likely diseases, severity ratings, organic/bio-control remedies, chemical treatments, and preventive guidance.
6. **Saved Farm Plots CRUD, CSV Export & Print Advisory**
   - SQLite database (`data/agrisense.db`) pre-seeded with **10 realistic regional farm plots**, **8 irrigation logs**, and **16 mandi reference prices**.
   - Full Create / Read / Update / Delete with search/region filters, automatic AI crop re-computation on save, `/api/export/csv` download, and print-friendly advisory layout.

---

## 🎨 Visual Design

Organic botanical light palette built entirely with offline CSS & inline SVGs:
- Background: `#F6F8F3` (Warm Cream-Sage)
- Cards: `#FFFFFF` (Crisp Botanical White)
- Primary Ink: `#1C2A1E` (Deep Soil)
- Primary Accent: `#2D6A4F` (Emerald Leaf)
- Secondary Accent: `#D97706` (Harvest Amber)
- Water Accent: `#0EA5E9` (Irrigation Blue)

---

## 🚀 Quick Start (Windows / Linux / macOS / Docker)

**Prerequisites:** Python 3.10+ (zero `pip install` needed!).

### Windows
Double-click `start.bat` or run:
```powershell
python -m app.server --port 8103
```

### Linux / macOS
```bash
chmod +x run.sh
./run.sh
```

### Docker
```bash
docker build -t agrisense-smartfarm .
docker run -p 8103:8103 agrisense-smartfarm
```

Open your browser at: **http://127.0.0.1:8103**

---

## 🔌 REST API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check & offline readiness |
| `GET` | `/api/dashboard` | KPIs, NPK bars, crop mix, logs & market prices |
| `GET` | `/api/crops` | 16 crop profiles, feature bounds & regional presets |
| `GET` | `/api/presets` | One-click regional soil profiles |
| `GET` | `/api/symptoms` | Plant disease symptom catalog |
| `GET` | `/api/market-prices` | Mandi reference prices table |
| `POST` | `/api/recommend` | Gaussian Naive Bayes Top-K crop prediction + Yield/Profit |
| `POST` | `/api/fertilizer` | NPK deficit solver & commercial DAP/Urea/MOP bag plan |
| `POST` | `/api/irrigation` | FAO-56 Hargreaves ET0 & 7-day irrigation schedule |
| `POST` | `/api/disease` | Rule-weighted symptom triage & treatment guidance |
| `GET` | `/api/plots` | List/filter farm plots (`?search=&region=`) |
| `POST` | `/api/plots` | Create farm plot (auto-runs GNB & profit simulation) |
| `GET` | `/api/plots/<id>` | Fetch single farm plot |
| `PUT` | `/api/plots/<id>` | Update plot & recalculate AI crop/yield |
| `DELETE` | `/api/plots/<id>` | Delete farm plot |
| `GET` | `/api/export/csv` | Download all plots & advisories as CSV |

---

## 🧪 Running Tests

```powershell
python -m unittest discover -s tests -v
```
Verified result: **15/15 tests passing** (GNB probabilities, 100% centroid accuracy across all 16 crops, DAP N-credit math, Liebig yield scaling, Hargreaves ET0, disease triage, SQLite CRUD, live HTTP REST API on ephemeral port `0`).

---

## 📁 Project Structure

```text
03_AgriSense_SmartFarm/
├── app/
│   ├── __init__.py
│   ├── db.py          # SQLite schema, WAL mode, idempotent seeding & CRUD
│   ├── engine.py      # GNB, NPK solver, Liebig yield, FAO-56 ET0, Disease triage
│   └── server.py      # Zero-dependency ThreadingHTTPServer REST API + static server
├── static/
│   ├── index.html     # Multi-tab SPA layout & bespoke SVG leaf+circuit logo
│   ├── styles.css     # Botanical light theme + responsive + print styles
│   └── app.js         # Offline JS controller & custom SVG charts (no CDNs)
├── tests/
│   └── test_app.py    # 15 unit & HTTP integration tests
├── data/
│   └── agrisense.db   # Auto-generated & seeded on first launch
├── Dockerfile
├── start.bat
├── run.sh
├── requirements.txt
├── .env.example
├── LICENSE
├── README.md
├── PROJECT_REPORT.md  # Full university report + math + 15 Viva Q&As
└── MONETIZATION.md    # Project centre pricing & demo guide
```

---

## 📄 License

MIT License — see [LICENSE](LICENSE).
