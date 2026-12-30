# AgriSense SmartFarm — Final-Year Academic Project Report

**Title:** AgriSense SmartFarm — Precision Agriculture Crop Recommendation, NPK Soil & Yield Predictor  
**Domain:** AgriTech / Smart Farming / Applied AI & Machine Learning  
**Target Departments:** B.Tech (CSE, AI&DS, ECE, Agri-IT), MCA  
**Tech Stack:** Python 3.12 (stdlib only), SQLite 3 (WAL mode), Vanilla HTML5 / CSS3 / ES6+, Custom Inline SVG Data Visualization  
**Default Port:** `8103`  

---

## 1. Abstract

Smallholder and mid-scale farmers frequently suffer suboptimal yields, excess fertilizer spending, and water stress due to generalized cropping decisions taken without quantitative soil-climate modeling. **AgriSense SmartFarm** presents a completely offline, zero-dependency precision agriculture web platform that transforms seven core field measurements — Nitrogen (`N`), Phosphorus (`P`), Potassium (`K`), Temperature, Relative Humidity, Soil pH, and Seasonal Rainfall — into actionable agronomic prescriptions.

The platform implements five deterministic, mathematically interpretable engines in pure Python: (1) a **Gaussian Naive Bayes (GNB)** classifier trained over 16 major Indian and global crops with log-sum-exp softmax normalization, (2) a sequential **NPK Fertilizer Deficit & Commercial Bag Solver** crediting DAP's co-nutrient nitrogen before sizing neem-coated Urea and MOP bags, (3) a **Liebig's Law of the Minimum** yield and profit simulator incorporating regional mandi prices, (4) an **FAO-56 Hargreaves–Samani ET0** evapotranspiration and 7-day irrigation scheduler, and (5) a **Rule-Weighted Plant Disease Symptom Triage** engine providing both organic and chemical interventions. All farm plots, soil tests, irrigation logs, and market prices persist locally in SQLite with full CRUD, CSV export, and print-ready advisory generation.

---

## 2. Problem Statement & Objectives

### Problem Statement
Conventional crop selection relies heavily on historical habit rather than real-time NPK soil chemistry and climate suitability. Similarly, flat-rate fertilizer dosing ignores existing soil reserves and co-nutrient nitrogen supplied by Di-Ammonium Phosphate (DAP), causing nitrate leaching and inflated input costs.

### Objectives
1. Deliver an **accurate, interpretable, 100% offline** crop recommendation engine requiring zero external APIs or pip dependencies.
2. Convert abstract nutrient deficits (kg/ha) into exact **commercial fertilizer bags** (45 kg Urea, 50 kg DAP, 50 kg MOP) with realistic INR cost estimates.
3. Predict realistic crop yield (t/ha) and net profit (₹/ha) while explicitly diagnosing the **limiting agronomic factor**.
4. Quantify daily irrigation volume in **liters/acre/day** using solar radiation geometry and stage-specific crop coefficients ($K_c$).
5. Provide rapid first-line **plant disease triage** with balanced organic and chemical control guidance.
6. Support end-to-end field record management via persistent SQLite storage, interactive SVG visualizations, CSV export, and printable reports.

---

## 3. System Architecture

```text
+-------------------------------------------------------------------+
|               Browser Client (Offline Vanilla SPA)                |
|  static/index.html · static/styles.css · static/app.js            |
|  Custom SVG Charts: NPK Bars · Radar · Donut · Deficit · Water    |
|  XSS-safe DOM escaping · Print Advisory CSS · Responsive Layout   |
+-------------------------------+-----------------------------------+
                                | HTTP / JSON (127.0.0.1:8103)
                                v
+-------------------------------------------------------------------+
|        Python ThreadingHTTPServer (app/server.py)                 |
|  Security Headers (CSP, nosniff, SAMEORIGIN) · Traversal Guard    |
|  REST Routes: /api/health, /api/dashboard, /api/recommend,        |
|  /api/fertilizer, /api/irrigation, /api/disease, /api/plots/*,    |
|  /api/crops, /api/presets, /api/symptoms, /api/export/csv         |
+---------------+-----------------------------------+---------------+
                |                                   |
                v                                   v
+-------------------------------+   +-------------------------------+
|  Agronomic Engine             |   |  Persistence Layer            |
|  (app/engine.py)              |   |  (app/db.py + SQLite 3 WAL)   |
|  1. Gaussian Naive Bayes      |   |  - farm_plots (10 seeded)     |
|  2. DAP->Urea->MOP Solver     |   |  - irrigation_logs (8 seeded) |
|  3. Liebig Yield & Profit     |   |  - market_prices (16 seeded)  |
|  4. FAO-56 Hargreaves ET0     |   |  Parameterized SQL (no SQLi)  |
|  5. Rule Disease Triage       |   |  Thread-locked writes         |
+-------------------------------+   +-------------------------------+
```

---

## 4. Mathematical Formulations

### 4.1 Gaussian Naive Bayes Crop Classifier
Given feature vector $\mathbf{x} = (x_1, x_2, \dots, x_7)$ corresponding to `(N, P, K, temperature, humidity, pH, rainfall)` and 16 equally-prior crop classes $c \in \mathcal{C}$ ($P(c) = 1/16$):

$$\ln P(c \mid \mathbf{x}) \propto \ln P(c) + \sum_{i=1}^{7} \left[ -\frac{1}{2}\ln(2\pi) - \ln(\sigma_{c,i}) - \frac{(x_i - \mu_{c,i})^2}{2\sigma_{c,i}^2} \right]$$

To prevent floating-point underflow on extreme soil readings, exact posterior probabilities are computed via **log-sum-exp softmax normalization**:

$$M = \max_{k} \ell_k, \qquad P(c \mid \mathbf{x}) = \frac{\exp(\ell_c - M)}{\sum_{k=1}^{16} \exp(\ell_k - M)}$$

This guarantees $\sum_{c=1}^{16} P(c \mid \mathbf{x}) = 1.0000$ across all valid and extreme inputs.

### 4.2 NPK Fertilizer Deficit & DAP Nitrogen-Credit Solver
Given crop target optimums $(N^*, P^*, K^*)$ and soil test values $(N_0, P_0, K_0)$ in kg/ha:

$$D_N = \max(0, N^* - N_0), \quad D_P = \max(0, P^* - P_0), \quad D_K = \max(0, K^* - K_0)$$

Commercial fertilizers are solved sequentially so phosphorus-bearing **DAP (18-46-0)** credits its nitrogen toward Urea:

1. $\text{DAP (kg/ha)} = D_P / 0.46$
2. $N_{\text{credit}} = 0.18 \times \text{DAP (kg/ha)}$
3. $\text{Urea (kg/ha)} = \max(0, D_N - N_{\text{credit}}) / 0.46$
4. $\text{MOP (kg/ha)} = D_K / 0.60$

Bag conversions use Indian retail pack weights and indicative MRPs: DAP **50 kg @ ₹1,350**, neem-coated Urea **45 kg @ ₹266.50**, and MOP **50 kg @ ₹1,700**. Area conversion uses $1\text{ ha} = 2.47105\text{ acres}$.

### 4.3 Liebig's Law of the Minimum Yield & Profit Simulator
Each feature $i$ receives a Gaussian suitability score peaking at $1.0$ at the crop optimum:

$$s_i = \exp\!\left(-\frac{1}{2}\left(\frac{x_i - \mu_{c,i}}{1.8\,\sigma_{c,i}}\right)^2\right)$$

The effective yield fraction combines the **limiting factor** ($s_{\min} = \min_i s_i$) with the overall mean suitability ($\bar{s}$):

$$f_{\text{Liebig}} = \text{clip}\!\left(0.60\,s_{\min} + 0.40\,\bar{s},\; 0.20,\; 1.00\right)$$

$$\hat{Y} = Y_{\text{potential}} \times f_{\text{Liebig}}, \qquad \text{Profit} = (\hat{Y} \times P_{\text{market}}) - (C_{\text{base}} + C_{\text{fert}})$$

$$\text{ROI\%} = \frac{\text{Profit}}{C_{\text{base}} + C_{\text{fert}}} \times 100, \qquad Y_{\text{breakeven}} = \frac{C_{\text{base}} + C_{\text{fert}}}{P_{\text{market}}}$$

### 4.4 FAO-56 Hargreaves–Samani ET0 Irrigation Scheduler
From latitude $\phi$ and day of year $J$, solar declination $\delta$, inverse relative distance $d_r$, and sunset hour angle $\omega_s$ yield extraterrestrial radiation $R_a$ (converted via $0.408\text{ mm}/\text{MJ m}^{-2}$):

$$ET_0^{\text{raw}} = 0.0023 \times (T_{\text{mean}} + 17.8) \times \sqrt{T_{\max} - T_{\min}} \times R_a$$

Adjusted with a bounded humidity advection factor $f_{RH} = \text{clip}(1 + (60 - RH)\cdot 0.003, 0.82, 1.15)$:

$$ET_c = K_c(\text{stage}) \times ET_0, \qquad I_{\text{net}} = \max(0, ET_c - P_{\text{eff}})$$

Volume conversion: $1\text{ mm}$ over $1\text{ acre} = 4{,}046.86\text{ L}$, and over $1\text{ ha} = 10{,}000\text{ L}$. Gross requirement accounts for 85% drip application efficiency ($I_{\text{gross}} = I_{\text{net}} / 0.85$).

### 4.5 Rule-Weighted Plant Disease Symptom Triage
For each disease signature $d$ with symptom weight map $W_d$ and user-selected symptom set $S$:

$$\text{Recall}_d = \frac{\sum_{s \in S \cap W_d} W_d(s)}{\sum_{s \in W_d} W_d(s)}, \qquad \text{Precision}_d = \frac{|S \cap W_d|}{|S|}$$

$$\text{Score}_d = (0.65\,\text{Recall}_d + 0.35\,\text{Precision}_d) \times \beta_{\text{crop}} \times \beta_{\text{env}}$$

where $\beta_{\text{crop}} = 1.20$ for crop-specific pathogens ($0.55$ otherwise) and $\beta_{\text{env}} = 1.12$ when field humidity and temperature fall inside the pathogen's conducive band.

---

## 5. Database Schema (SQLite 3, WAL Mode)

### `farm_plots`
| Column | Type | Notes |
|--------|------|-------|
| `id` | INTEGER PK | Auto-increment |
| `plot_name`, `farmer_name`, `region`, `soil_type` | TEXT | Plot metadata |
| `area_acres` | REAL | Field size |
| `n_kg_ha`, `p_kg_ha`, `k_kg_ha` | REAL | Soil macronutrients |
| `temperature`, `humidity`, `ph`, `rainfall` | REAL | Environmental readings |
| `recommended_crop` | TEXT | Auto-computed via GNB |
| `confidence_pct` | REAL | Top-1 softmax confidence |
| `expected_yield_t_ha`, `est_net_profit_ha` | REAL | Auto-computed via Liebig model |
| `notes`, `created_at`, `updated_at` | TEXT | Audit fields |

### `irrigation_logs`
Stores `id`, `plot_id` (FK → `farm_plots.id`, `ON DELETE SET NULL`), `log_date`, `crop_name`, `et0_mm`, `etc_mm`, `rain_mm`, `net_irr_mm`, `liters_applied`, `method`, `created_at`.

### `market_prices`
Stores `crop_id` (PK), `crop_name`, `category`, `season`, `price_inr_per_tonne`, `price_inr_per_quintal`, `trend`, `updated_at`.

---

## 6. Verification & Automated Test Results

Executed using Python 3.12 `unittest`:
```text
python -m unittest discover -s tests -v
----------------------------------------------------------------------
Ran 15 tests in 1.306s

OK
```

| Test Module | Tests | Verified Scope | Result |
|-------------|-------|----------------|--------|
| `TestAgriSenseEngine` | 8 | GNB Σp=1, 100% centroid accuracy (16/16 crops), log-sum-exp stability, DAP N-credit math, surplus zero-bags, Liebig limiting factor, Hargreaves ET0 & L/acre, disease triage ranking | **8/8 PASS** |
| `TestAgriSenseDatabase` | 3 | Idempotent seeding (10 plots, 16 prices), full CRUD + AI recalculation on update, dashboard aggregation | **3/3 PASS** |
| `TestAgriSenseHTTPAPI` | 4 | Live `ThreadingHTTPServer` on port `0` (health, metadata, security headers, ML POST endpoints, Plots REST CRUD, CSV export, static serving, 404/400 error handling) | **4/4 PASS** |

---

## 7. Security & Engineering Practices

- **SQL Injection Prevention:** 100% parameterized SQLite queries (`?` placeholders).
- **XSS Prevention:** Strict HTML escaping helper (`esc()`) on all dynamic table/chart/card interpolations; zero inline dynamic event handlers.
- **Content Security Policy:** `default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self';`.
- **Path Traversal Guard:** Static file serving resolves canonical paths and verifies containment inside `static/`.
- **Payload Guard:** Request body size capped at 1 MB; malformed JSON returns clean `400 Bad Request`.
- **Offline Determinism:** Zero CDN fonts, zero external JS libraries, zero cloud API dependencies.

---

## 8. 15 Viva-Voce Questions & Model Answers

1. **Why did you choose Gaussian Naive Bayes over a Deep Neural Network?**  
   GNB is mathematically interpretable, fast ($O(C \cdot d)$ inference), outputs calibrated probabilities, works reliably on compact parametric agronomic profiles without GPU training, and achieves 100% centroid accuracy across all 16 crops.
2. **Why is log-sum-exp used in the softmax step?**  
   Multiplying 7 small Gaussian PDF densities can underflow IEEE-754 floats to `0.0`. Computing log-likelihoods and subtracting the maximum log-posterior $M$ before `exp()` guarantees numerical stability and exact normalization ($\sum p = 1$).
3. **What is the "naive" assumption in Naive Bayes, and does it hold for soil data?**  
   It assumes features are conditionally independent given the crop class. In reality temperature and humidity correlate slightly, yet GNB remains a remarkably strong classifier because decision boundaries depend only on class rank ordering.
4. **Why must DAP be solved before Urea in the fertilizer calculator?**  
   DAP (`18-46-0`) contains **18% Nitrogen** alongside 46% Phosphorus. Solving DAP first and crediting $0.18 \times \text{DAP}_{\text{kg}}$ prevents over-applying Urea, saving money and reducing nitrate leaching and crop lodging.
5. **What is Liebig's Law of the Minimum?**  
   Proposed by Justus von Liebig: plant growth is capped not by total resources available, but by the scarcest essential resource (the limiting factor). Our simulator weights `limiting_score` at 60% and `mean_score` at 40%.
6. **How is daily ET0 computed without a full weather station?**  
   Using the **FAO-56 Hargreaves–Samani equation**, which requires only latitude, day of year (for solar radiation $R_a$), and daily $T_{\min}/T_{\max}$ — ideal for rural farms lacking wind-speed and net-radiometer sensors.
7. **What is the difference between ET0 and ETc?**  
   $ET_0$ is reference evapotranspiration from a hypothetical well-watered grass surface. $ET_c = K_c \times ET_0$ scales it by the crop's growth-stage coefficient $K_c$ (lower at initial emergence, peak at flowering/mid-season).
8. **How many liters of water equal 1 mm depth over 1 acre?**  
   $1\text{ acre} = 4{,}046.856\text{ m}^2$. A depth of $1\text{ mm} = 0.001\text{ m}$ equals $4.046856\text{ m}^3 = 4{,}046.86\text{ liters}$.
9. **How does effective rainfall ($P_{eff}$) differ from raw rainfall?**  
   Not all rain enters the root zone; some runs off or evaporates. We apply a simplified USDA SCS ratio (65%–80%, capped at 25 mm/day) so irrigation isn't prematurely cancelled during heavy storms.
10. **Why is your fertilizer bag size for Urea 45 kg instead of 50 kg?**  
    Following Government of India neem-coated Urea policy, standard subsidized retail Urea bags weigh **45 kg** at ₹266.50 MRP, while DAP and MOP remain **50 kg** bags.
11. **How does the Disease Triage engine avoid false positives across crops?**  
    It combines weighted symptom recall (65%) and precision (35%), applies a `1.20×` boost for crop-specific pathogens vs `0.55×` for non-specific matches, and adds a `1.12×` climate-conduciveness bonus when RH/temperature match the pathogen's outbreak window.
12. **How do you prevent SQL injection and XSS attacks in this app?**  
    Every SQL query uses parameterized `?` bindings, and the SPA passes every dynamic string through an HTML entity escaper (`esc()`) alongside strict CSP headers and static path canonicalization.
13. **Why use SQLite WAL (Write-Ahead Logging) mode?**  
    WAL allows concurrent readers alongside a writer without locking errors, which is critical when a multi-threaded HTTP server (`ThreadingHTTPServer`) serves dashboard reads while plots are being saved.
14. **How could real IoT hardware (ESP32 / LoRa) be integrated?**  
    An ESP32 node with RS485 NPK, DHT22 (temp/humidity), and capacitive moisture sensors can simply HTTP `POST` JSON readings to `/api/plots` or `/api/recommend` — zero backend rewrite required.
15. **What are the future enhancements planned?**  
    Adding live IMD weather integration, multilingual regional voice advisory (Tamil/Hindi/Telugu), satellite NDVI overlay via Sentinel-2, and a CNN leaf-image classifier running via ONNX Runtime.

---

## 9. References (IEEE Format)

1. R. G. Allen, L. S. Pereira, D. Raes, and M. Smith, *Crop Evapotranspiration — Guidelines for Computing Crop Water Requirements*, FAO Irrigation and Drainage Paper 56, Rome: FAO, 1998.
2. G. H. Hargreaves and Z. A. Samani, "Reference crop evapotranspiration from temperature," *Applied Engineering in Agriculture*, vol. 1, no. 2, pp. 96–99, 1985.
3. Indian Council of Agricultural Research (ICAR), *Handbook of Agriculture*, 6th ed., New Delhi: Directorate of Knowledge Management in Agriculture, 2022.
4. T. M. Mitchell, *Machine Learning*, New York: McGraw-Hill, 1997 (Chapter 6: Bayesian Learning & Naive Bayes Classifiers).
5. J. von Liebig, *Organic Chemistry in its Applications to Agriculture and Physiology*, London: Taylor & Walton, 1840.
6. Ministry of Agriculture & Farmers Welfare, Government of India, *Minimum Support Prices (MSP) & Soil Health Card Scheme Guidelines*, 2025–26.
7. USDA Soil Conservation Service, *Irrigation Water Requirements*, Technical Release No. 21, Washington, D.C., 1970.
