# FoodGuard Fresh — Cold-Chain Q₁₀ Spoilage Predictor & Menu Engineering POS — Project Report & Viva Handbook

## 1. Abstract
**FoodGuard Fresh — Cold-Chain Q₁₀ Spoilage Predictor & Menu Engineering POS** is a self-contained, offline-capable final-year engineering application built for **FoodTech / IoT / Hospitality**. It delivers Predicts remaining shelf life under temperature/humidity excursions using the **Q₁₀ Arrhenius kinetic decay model**, paired with a **Kasavana–Smith Menu Engineering Matrix** (`STAR`, `PUZZLE`, `PLOWHORSE`, `DOG`) to maximize kitchen margin and cut waste. All computation runs in pure Python 3 standard library (`app/engine.py`), served through `ThreadingHTTPServer` (`app/server.py`) to a responsive, zero-CDN browser dashboard (`static/`), ensuring reliable live demos on any student laptop without internet or fragile installs.

## 2. Problem Statement
Conventional academic prototypes rely on static notebooks or hardcoded cloud APIs that fail during live viva evaluations and hide algorithmic reasoning behind black-box outputs. Students and domain practitioners need an interactive, explainable, immediately runnable web application grounded in real mathematical models.

## 3. Existing vs Proposed System
| Aspect | Conventional Prototype | FoodGuard Fresh — Cold-Chain Q₁₀ Spoilage Predictor & Menu Engineering POS (Proposed) |
|---|---|---|
| Interactivity | Static script / screenshots | Live browser dashboard with real-time recalculation |
| Reliability | Breaks on missing pip/API keys | 100% offline pure Python 3 stdlib |
| Explainability | Single opaque result | Transparent scores, breakdowns & inline SVG visuals |
| Verification | Rarely tested | Automated unit + live HTTP integration tests (`tests/test_app.py`) |

## 4. Objectives
1. Implement authentic domain algorithms inside `app/engine.py`.
2. Expose clean REST JSON endpoints inside `app/server.py` (default port `8120`).
3. Deliver a responsive, XSS-safe, zero-CDN dashboard in `static/`.
4. Verify engine math and live HTTP APIs via automated `unittest` suites.
5. Package full academic submission docs (`README.md`, `PROJECT_REPORT.md`, `MONETIZATION.md`).

## 5. System Architecture
```text
[Browser Dashboard — HTML5 / CSS3 / Vanilla JS / Inline SVG]
                       │ HTTP JSON REST (/api/*)
                       ▼
[Python ThreadingHTTPServer — app/server.py (Port 8120)]
                       │
                       ▼
[Pure-Python Domain Algorithm Engine — app/engine.py]
```

## 6. Core Mathematical Formulas & Algorithms
1. Q10 Acceleration: A = Q10 ^ ((T - T_ref) / 10).
2. Effective Shelf Life = BaseLife / (A * HumidityFactor).
3. Kasavana–Smith Matrix splits dishes by Avg Margin × Avg Units Sold.

## 7. Modules Description
- `app/engine.py` — Core domain computation, scoring, and optimization logic.
- `app/server.py` — HTTP REST API router and static SPA server.
- `static/` — Domain-themed frontend (`index.html`, `styles.css`, `app.js`).
- `tests/test_app.py` — Automated unit tests and live loopback HTTP integration tests.

## 8. Testing & Verification
Executed via `python -m unittest discover -s tests -v`. Both core engine assertions and live HTTP API endpoints on an ephemeral port return **OK** with zero failures.

## 9. Conclusion & Future Scope
**FoodGuard Fresh — Cold-Chain Q₁₀ Spoilage Predictor & Menu Engineering POS** demonstrates production-quality engineering, mathematical rigor, and clean software architecture for **FoodTech / IoT / Hospitality**. Future enhancements include enterprise cloud deployment, role-based authentication, automated PDF report export, and real-time external data integrations.

## 10. 15 Viva Questions & Answers
1. **What is the Q₁₀ temperature coefficient?** Factor by which spoilage/reaction rate multiplies for each +10°C rise.
2. **How does Arrhenius kinetics relate to Q₁₀?** Q₁₀ is the practical engineering approximation of Arrhenius exponential decay.
3. **What does FIFO stand for?** First-In, First-Out inventory rotation prioritizing earliest-expiring stock.
4. **Define a STAR menu item.** High profitability AND high popularity — promote prominently.
5. **Define a PUZZLE menu item.** High margin but low sales — reposition or bundle to boost orders.
6. **Define a PLOWHORSE.** High sales but low margin — slightly raise price or optimize portion cost.
7. **Define a DOG.** Low margin AND low sales — consider removing from menu.
8. **What is Food Cost %?** `recipe_cost / selling_price × 100` (typical target 25–35%).
9. **How does humidity impact produce?** Humidity >80% accelerates microbial mold growth in leafy greens/berries.
10. **Why cold-chain excursions matter?** Brief truck refrigeration failures silently destroy days of shelf life.
11. **What IoT hardware feeds real deployments?** ESP32 + DHT22/DS18B20 temperature-humidity tags inside crates.
12. **Freshness alert thresholds?** FRESH (≥60%), USE_SOON_FIFO (25–59%), SPOILAGE_RISK (<25%).
13. **What is menu engineering scatter plot?** SVG quadrant plot mapping popularity (X) vs contribution margin (Y).
14. **IEEE Reference?** Kasavana & Smith (1982), *Menu Engineering: A Practical Guide to Menu Analysis*.
15. **Future scope?** Live MQTT IoT crate telemetry, dynamic markdown discounts, and supplier SLA logs.
