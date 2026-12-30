# LearnLoop SM2 — Adaptive Spaced Repetition & Knowledge Tracing — Project Report & Viva Handbook

## 1. Abstract
**LearnLoop SM2 — Adaptive Spaced Repetition & Knowledge Tracing** is a self-contained, offline-capable final-year engineering application built for **EdTech / Cognitive AI**. It delivers SuperMemo-2 (SM-2) interval scheduling, Bayesian Knowledge Tracing (BKT) latent mastery estimation, and Ebbinghaus forgetting-curve SVG visualization. All computation runs in pure Python 3 standard library (`app/engine.py`), served through `ThreadingHTTPServer` (`app/server.py`) to a responsive, zero-CDN browser dashboard (`static/`), ensuring reliable live demos on any student laptop without internet or fragile installs.

## 2. Problem Statement
Conventional academic prototypes rely on static notebooks or hardcoded cloud APIs that fail during live viva evaluations and hide algorithmic reasoning behind black-box outputs. Students and domain practitioners need an interactive, explainable, immediately runnable web application grounded in real mathematical models.

## 3. Existing vs Proposed System
| Aspect | Conventional Prototype | LearnLoop SM2 — Adaptive Spaced Repetition & Knowledge Tracing (Proposed) |
|---|---|---|
| Interactivity | Static script / screenshots | Live browser dashboard with real-time recalculation |
| Reliability | Breaks on missing pip/API keys | 100% offline pure Python 3 stdlib |
| Explainability | Single opaque result | Transparent scores, breakdowns & inline SVG visuals |
| Verification | Rarely tested | Automated unit + live HTTP integration tests (`tests/test_app.py`) |

## 4. Objectives
1. Implement authentic domain algorithms inside `app/engine.py`.
2. Expose clean REST JSON endpoints inside `app/server.py` (default port `8113`).
3. Deliver a responsive, XSS-safe, zero-CDN dashboard in `static/`.
4. Verify engine math and live HTTP APIs via automated `unittest` suites.
5. Package full academic submission docs (`README.md`, `PROJECT_REPORT.md`, `MONETIZATION.md`).

## 5. System Architecture
```text
[Browser Dashboard — HTML5 / CSS3 / Vanilla JS / Inline SVG]
                       │ HTTP JSON REST (/api/*)
                       ▼
[Python ThreadingHTTPServer — app/server.py (Port 8113)]
                       │
                       ▼
[Pure-Python Domain Algorithm Engine — app/engine.py]
```

## 6. Core Mathematical Formulas & Algorithms
1. R(t) = exp(-t / S) models exponential retention decay over time.
2. SM-2: EF' = max(1.3, EF + (0.1 - (5-q)(0.08 + (5-q)0.02))).
3. BKT posterior update: P(L_t | obs) using slip (0.10), guess (0.20), and learn transit (0.15).

## 7. Modules Description
- `app/engine.py` — Core domain computation, scoring, and optimization logic.
- `app/server.py` — HTTP REST API router and static SPA server.
- `static/` — Domain-themed frontend (`index.html`, `styles.css`, `app.js`).
- `tests/test_app.py` — Automated unit tests and live loopback HTTP integration tests.

## 8. Testing & Verification
Executed via `python -m unittest discover -s tests -v`. Both core engine assertions and live HTTP API endpoints on an ephemeral port return **OK** with zero failures.

## 9. Conclusion & Future Scope
**LearnLoop SM2 — Adaptive Spaced Repetition & Knowledge Tracing** demonstrates production-quality engineering, mathematical rigor, and clean software architecture for **EdTech / Cognitive AI**. Future enhancements include enterprise cloud deployment, role-based authentication, automated PDF report export, and real-time external data integrations.

## 10. 15 Viva Questions & Answers
1. **What is SM-2?** SuperMemo-2 spaced repetition algorithm optimizing review intervals from recall quality 0–5.
2. **Why clamp EF ≥ 1.3?** Prevents interval collapse on difficult cards.
3. **What happens if quality < 3?** Resets repetitions to 0 and interval to 1 day.
4. **What are the first two intervals for q ≥ 3?** 1 day after first recall, 6 days after second recall.
5. **What is Bayesian Knowledge Tracing (BKT)?** Two-state Hidden Markov Model estimating probability a student knows a skill.
6. **Define Slip vs Guess.** Slip = knows skill yet answers wrong; Guess = does not know yet answers right.
7. **What is P(Transit)?** Probability of transitioning from unmastered to mastered after a practice step.
8. **Explain the Ebbinghaus forgetting curve.** Retention drops exponentially R(t)=e^(-t/S) unless reinforced by review.
9. **How does deck sorting prioritize study?** Sorted ascending by BKT mastery so weakest concepts surface first.
10. **What is active recall?** Retrieving answers from memory instead of passive rereading.
11. **How is state persisted?** SQLite `cards` table tracks reps, interval, ease, mastery, and timestamp.
12. **Time complexity per review?** O(1) arithmetic update + single-row SQL update.
13. **What differentiates SM-2 from fixed schedules?** Adapts spacing dynamically to each learner's memory strength.
14. **IEEE Reference?** Corbett & Anderson (1995), 'Knowledge Tracing: Modeling the Acquisition of Procedural Knowledge.'
15. **Future scope?** FSRS / Duolingo Half-Life Regression and PDF-to-flashcard generation.
