# StockIQ Forecast — Demand Forecasting & EOQ ABC-XYZ Inventory Optimizer — Project Report & Viva Handbook

## 1. Abstract
**StockIQ Forecast — Demand Forecasting & EOQ ABC-XYZ Inventory Optimizer** is a self-contained, offline-capable final-year engineering application built for **Supply Chain / Operations Research**. It delivers Economic Order Quantity (EOQ), 95% service-level Safety Stock, Reorder Point (ROP), ABC-XYZ matrix classification, and single exponential smoothing forecasting with MAPE. All computation runs in pure Python 3 standard library (`app/engine.py`), served through `ThreadingHTTPServer` (`app/server.py`) to a responsive, zero-CDN browser dashboard (`static/`), ensuring reliable live demos on any student laptop without internet or fragile installs.

## 2. Problem Statement
Conventional academic prototypes rely on static notebooks or hardcoded cloud APIs that fail during live viva evaluations and hide algorithmic reasoning behind black-box outputs. Students and domain practitioners need an interactive, explainable, immediately runnable web application grounded in real mathematical models.

## 3. Existing vs Proposed System
| Aspect | Conventional Prototype | StockIQ Forecast — Demand Forecasting & EOQ ABC-XYZ Inventory Optimizer (Proposed) |
|---|---|---|
| Interactivity | Static script / screenshots | Live browser dashboard with real-time recalculation |
| Reliability | Breaks on missing pip/API keys | 100% offline pure Python 3 stdlib |
| Explainability | Single opaque result | Transparent scores, breakdowns & inline SVG visuals |
| Verification | Rarely tested | Automated unit + live HTTP integration tests (`tests/test_app.py`) |

## 4. Objectives
1. Implement authentic domain algorithms inside `app/engine.py`.
2. Expose clean REST JSON endpoints inside `app/server.py` (default port `8114`).
3. Deliver a responsive, XSS-safe, zero-CDN dashboard in `static/`.
4. Verify engine math and live HTTP APIs via automated `unittest` suites.
5. Package full academic submission docs (`README.md`, `PROJECT_REPORT.md`, `MONETIZATION.md`).

## 5. System Architecture
```text
[Browser Dashboard — HTML5 / CSS3 / Vanilla JS / Inline SVG]
                       │ HTTP JSON REST (/api/*)
                       ▼
[Python ThreadingHTTPServer — app/server.py (Port 8114)]
                       │
                       ▼
[Pure-Python Domain Algorithm Engine — app/engine.py]
```

## 6. Core Mathematical Formulas & Algorithms
1. EOQ = sqrt(2 * D * S / H).
2. Safety Stock = Z * sigma_d * sqrt(L), with Z = 1.65 (95% service level).
3. ROP = (D/365) * L + Safety Stock; Exponential Smoothing: F_{t+1} = alpha*A_t + (1-alpha)*F_t.

## 7. Modules Description
- `app/engine.py` — Core domain computation, scoring, and optimization logic.
- `app/server.py` — HTTP REST API router and static SPA server.
- `static/` — Domain-themed frontend (`index.html`, `styles.css`, `app.js`).
- `tests/test_app.py` — Automated unit tests and live loopback HTTP integration tests.

## 8. Testing & Verification
Executed via `python -m unittest discover -s tests -v`. Both core engine assertions and live HTTP API endpoints on an ephemeral port return **OK** with zero failures.

## 9. Conclusion & Future Scope
**StockIQ Forecast — Demand Forecasting & EOQ ABC-XYZ Inventory Optimizer** demonstrates production-quality engineering, mathematical rigor, and clean software architecture for **Supply Chain / Operations Research**. Future enhancements include enterprise cloud deployment, role-based authentication, automated PDF report export, and real-time external data integrations.

## 10. 15 Viva Questions & Answers
1. **What is EOQ?** Order quantity minimizing combined annual ordering and holding costs.
2. **What does Z = 1.65 represent?** 95% one-sided normal service level against stockouts.
3. **Define Reorder Point (ROP).** Inventory threshold triggering a new purchase order before lead time runs out.
4. **What is Safety Stock?** Buffer stock protecting against demand spikes during supplier lead time.
5. **Explain ABC classification.** Pareto grouping by annual consumption value: A ≤70%, B ≤90%, C >90%.
6. **Explain XYZ classification.** Grouping by demand coefficient of variation (CV): X stable, Y moderate, Z erratic.
7. **What is alpha in exponential smoothing?** Smoothing weight (0–1) controlling responsiveness to recent demand.
8. **What is MAPE?** Mean Absolute Percentage Error measuring forecast accuracy.
9. **Define Days of Cover.** Current on-hand stock divided by average daily demand.
10. **When is EXCESS flagged?** When on_hand exceeds ROP + 1.4 × EOQ.
11. **How is lead time factored?** Multiplies daily demand and scales safety stock by sqrt(lead_days).
12. **Why store SKUs in SQLite?** Zero-setup offline ERP-style persistence.
13. **Time complexity of ABC-XYZ?** O(n log n) sorting SKUs descending by annual value.
14. **IEEE Reference?** Harris (1913) EOQ model; Silver, Pyke & Thomas, Inventory & Production Management.
15. **Future scope?** Holt-Winters seasonality, supplier multi-echelon optimization, and barcode scan integration.
