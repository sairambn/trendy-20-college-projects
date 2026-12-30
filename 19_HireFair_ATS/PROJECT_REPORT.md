# HireFair ATS — Responsible AI Bias Audit & Inclusive JD Checker — Project Report & Viva Handbook

## 1. Abstract
**HireFair ATS — Responsible AI Bias Audit & Inclusive JD Checker** is a self-contained, offline-capable final-year engineering application built for **HRTech / Responsible AI**. It delivers Audits hiring fairness using the **EEOC 4/5ths (80%) disparate-impact rule** and scans job descriptions for coded/exclusionary phrasing (`ninja`, `rockstar`, `young and energetic`, `manpower`) with inclusive replacements. All computation runs in pure Python 3 standard library (`app/engine.py`), served through `ThreadingHTTPServer` (`app/server.py`) to a responsive, zero-CDN browser dashboard (`static/`), ensuring reliable live demos on any student laptop without internet or fragile installs.

## 2. Problem Statement
Conventional academic prototypes rely on static notebooks or hardcoded cloud APIs that fail during live viva evaluations and hide algorithmic reasoning behind black-box outputs. Students and domain practitioners need an interactive, explainable, immediately runnable web application grounded in real mathematical models.

## 3. Existing vs Proposed System
| Aspect | Conventional Prototype | HireFair ATS — Responsible AI Bias Audit & Inclusive JD Checker (Proposed) |
|---|---|---|
| Interactivity | Static script / screenshots | Live browser dashboard with real-time recalculation |
| Reliability | Breaks on missing pip/API keys | 100% offline pure Python 3 stdlib |
| Explainability | Single opaque result | Transparent scores, breakdowns & inline SVG visuals |
| Verification | Rarely tested | Automated unit + live HTTP integration tests (`tests/test_app.py`) |

## 4. Objectives
1. Implement authentic domain algorithms inside `app/engine.py`.
2. Expose clean REST JSON endpoints inside `app/server.py` (default port `8119`).
3. Deliver a responsive, XSS-safe, zero-CDN dashboard in `static/`.
4. Verify engine math and live HTTP APIs via automated `unittest` suites.
5. Package full academic submission docs (`README.md`, `PROJECT_REPORT.md`, `MONETIZATION.md`).

## 5. System Architecture
```text
[Browser Dashboard — HTML5 / CSS3 / Vanilla JS / Inline SVG]
                       │ HTTP JSON REST (/api/*)
                       ▼
[Python ThreadingHTTPServer — app/server.py (Port 8119)]
                       │
                       ▼
[Pure-Python Domain Algorithm Engine — app/engine.py]
```

## 6. Core Mathematical Formulas & Algorithms
1. Selection Rate_g = selected_g / applicants_g.
2. Disparate Impact Ratio = min(rate_g) / max(rate_g).
3. EEOC 4/5ths Fairness Pass iff DI Ratio ≥ 0.80.

## 7. Modules Description
- `app/engine.py` — Core domain computation, scoring, and optimization logic.
- `app/server.py` — HTTP REST API router and static SPA server.
- `static/` — Domain-themed frontend (`index.html`, `styles.css`, `app.js`).
- `tests/test_app.py` — Automated unit tests and live loopback HTTP integration tests.

## 8. Testing & Verification
Executed via `python -m unittest discover -s tests -v`. Both core engine assertions and live HTTP API endpoints on an ephemeral port return **OK** with zero failures.

## 9. Conclusion & Future Scope
**HireFair ATS — Responsible AI Bias Audit & Inclusive JD Checker** demonstrates production-quality engineering, mathematical rigor, and clean software architecture for **HRTech / Responsible AI**. Future enhancements include enterprise cloud deployment, role-based authentication, automated PDF report export, and real-time external data integrations.

## 10. 15 Viva Questions & Answers
1. **What is the EEOC 4/5ths rule?** Selection rate of any protected group must be ≥80% of the highest group's rate.
2. **What is disparate impact?** Unintentional systemic bias where seemingly neutral criteria exclude a group.
3. **Why audit job descriptions?** Coded words (`rockstar`, `aggressive`, `native speaker`) deter diverse applicants.
4. **How is inclusivity score calculated?** `max(10, 100 - 14 × flagged_terms)`.
5. **What is algorithmic bias in hiring?** Models inheriting historical skew from past human hiring decisions.
6. **What is blind screening?** Hiding names, photos, age, and gender cues during initial review.
7. **Difference between equality and fairness metrics?** Demographic parity (4/5ths) vs equalized odds (error-rate parity).
8. **Why warn at DI < 0.80?** Threshold flags potential adverse impact warranting structured review.
9. **What causes small-sample noise?** Small cohorts shift selection ratios sharply; pair with Fisher exact test.
10. **What is structured interviewing?** Using identical weighted rubrics across candidates to minimize bias.
11. **Why case-insensitive regex matching?** Catches capitalized headings and bullet text reliably.
12. **How are replacements helpful?** Gives recruiters immediate actionable rewrites instead of just errors.
13. **Ethical note?** Statistical audit aids fairness review; legal compliance needs counsel.
14. **IEEE Reference?** Feldman et al. (2015), 'Certifying and Removing Disparate Impact,' ACM KDD.
15. **Future scope?** Statistical parity significance testing, blind PDF redactor, and audit trails.
