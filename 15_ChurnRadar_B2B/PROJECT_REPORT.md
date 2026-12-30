# ChurnRadar B2B — Customer Churn Prediction & Cohort Retention Platform — Project Report & Viva Handbook

## 1. Abstract
**ChurnRadar B2B — Customer Churn Prediction & Cohort Retention Platform** is a self-contained, offline-capable final-year engineering application built for **B2B SaaS / Data Science**. It delivers Logistic churn propensity model (usage drop, tickets, NPS, login recency, failed payments), NRR/GRR SaaS KPIs, ARR-at-risk, cohort retention heatmap, and automated save playbooks. All computation runs in pure Python 3 standard library (`app/engine.py`), served through `ThreadingHTTPServer` (`app/server.py`) to a responsive, zero-CDN browser dashboard (`static/`), ensuring reliable live demos on any student laptop without internet or fragile installs.

## 2. Problem Statement
Conventional academic prototypes rely on static notebooks or hardcoded cloud APIs that fail during live viva evaluations and hide algorithmic reasoning behind black-box outputs. Students and domain practitioners need an interactive, explainable, immediately runnable web application grounded in real mathematical models.

## 3. Existing vs Proposed System
| Aspect | Conventional Prototype | ChurnRadar B2B — Customer Churn Prediction & Cohort Retention Platform (Proposed) |
|---|---|---|
| Interactivity | Static script / screenshots | Live browser dashboard with real-time recalculation |
| Reliability | Breaks on missing pip/API keys | 100% offline pure Python 3 stdlib |
| Explainability | Single opaque result | Transparent scores, breakdowns & inline SVG visuals |
| Verification | Rarely tested | Automated unit + live HTTP integration tests (`tests/test_app.py`) |

## 4. Objectives
1. Implement authentic domain algorithms inside `app/engine.py`.
2. Expose clean REST JSON endpoints inside `app/server.py` (default port `8115`).
3. Deliver a responsive, XSS-safe, zero-CDN dashboard in `static/`.
4. Verify engine math and live HTTP APIs via automated `unittest` suites.
5. Package full academic submission docs (`README.md`, `PROJECT_REPORT.md`, `MONETIZATION.md`).

## 5. System Architecture
```text
[Browser Dashboard — HTML5 / CSS3 / Vanilla JS / Inline SVG]
                       │ HTTP JSON REST (/api/*)
                       ▼
[Python ThreadingHTTPServer — app/server.py (Port 8115)]
                       │
                       ▼
[Pure-Python Domain Algorithm Engine — app/engine.py]
```

## 6. Core Mathematical Formulas & Algorithms
1. Logistic churn: P(churn) = 1 / (1 + exp(-z)) over behavioral & billing signals.
2. Health Score = 100 - Churn Probability %.
3. ARR at Risk = MRR * 12 * P(churn).

## 7. Modules Description
- `app/engine.py` — Core domain computation, scoring, and optimization logic.
- `app/server.py` — HTTP REST API router and static SPA server.
- `static/` — Domain-themed frontend (`index.html`, `styles.css`, `app.js`).
- `tests/test_app.py` — Automated unit tests and live loopback HTTP integration tests.

## 8. Testing & Verification
Executed via `python -m unittest discover -s tests -v`. Both core engine assertions and live HTTP API endpoints on an ephemeral port return **OK** with zero failures.

## 9. Conclusion & Future Scope
**ChurnRadar B2B — Customer Churn Prediction & Cohort Retention Platform** demonstrates production-quality engineering, mathematical rigor, and clean software architecture for **B2B SaaS / Data Science**. Future enhancements include enterprise cloud deployment, role-based authentication, automated PDF report export, and real-time external data integrations.

## 10. 15 Viva Questions & Answers
1. **Difference between NRR and GRR?** NRR includes expansion/upsell revenue (can exceed 100%); GRR caps at 100%.
2. **Why weight failed payments heavily?** Involuntary churn from expired cards is an acute cancellation signal.
3. **What is a Cohort Retention Heatmap?** Grid tracking % of customers from a signup quarter remaining active each month.
4. **Define MRR and ARR.** Monthly Recurring Revenue and annualized value (MRR × 12).
5. **Why use logistic sigmoid?** Maps unbounded linear risk factors smoothly into [0, 1] probabilities.
6. **What is Net Promoter Score (NPS)?** 0–10 customer advocacy metric where detractors (0–6) correlate with churn.
7. **What are the 3 risk tiers?** CRITICAL (≥70%), AT_RISK (42–69%), HEALTHY (<42%).
8. **What is a save playbook?** Automated Customer Success action tailored to the account's risk tier.
9. **What is LTV:CAC?** Lifetime Value divided by Customer Acquisition Cost (healthy SaaS target >3×).
10. **What is involuntary vs voluntary churn?** Payment failure vs deliberate cancellation.
11. **Why prioritize by ARR at risk?** Focuses CSM effort on highest revenue impact first.
12. **How is data stored?** SQLite `accounts` table with instant dashboard aggregation.
13. **Security note?** All account names escaped before DOM insertion.
14. **IEEE Reference?** Fader & Hardie (2007), Customer-Base Valuation & Retention Models.
15. **Future scope?** Survival analysis (Cox PH), Slack alerts, and Stripe webhook ingestion.
