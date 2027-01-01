# LearnLoop SM2 — Adaptive Learning & Bayesian Knowledge Tracing

> **Final-Year Capstone / EdTech & Cognitive AI Project**  
> **Departments:** B.Tech CSE · AI & DS · EdTech · MCA  
> **Stack:** Pure Python 3.10+ Standard Library · SQLite (`data/learnloop.db`) · Offline HTML/CSS/SVG UI  
> **Dependencies:** **Zero external `pip` packages · Zero CDNs · 100% offline-ready · Default Port `8113`**

---

## Overview

**LearnLoop SM2** is an adaptive spaced-repetition and learner-modeling platform that fuses **SuperMemo-2 (SM-2, Wozniak 1987)** scheduling with **Bayesian Knowledge Tracing (BKT, Corbett & Anderson 1995)** and **Ebbinghaus exponential forgetting curves**. Every flashcard review dynamically adjusts the card's next interval, easiness factor (`EF`), probabilistic mastery score, and cohort retention curve.

---

## Key Features

- **Authentic SuperMemo-2 Scheduler (`sm2_update()`):** Grades recalls on a `0–5` quality scale; resets interval to `1 day` and repetitions to `0` on failure (`q < 3`), progresses `1d → 6d → round(interval × EF)` on success, and updates `ease` with a hard floor of `1.3`.
- **Bayesian Knowledge Tracing (`bkt_update()`):** Updates latent mastery probability `P(L)` after every review using configurable transition (`p_transit = 0.15`), slip (`p_slip = 0.10`), and guess (`p_guess = 0.20`) parameters, clamped to `[0.01, 0.99]`.
- **Ebbinghaus Forgetting Curve (`forgetting_curve()`):** Models predicted 30-day memory retention `R(t) = exp(-t / S)` sampled every 2 days from average card stability `S = max(2.0, avg_interval × 1.6)`.
- **Weakest-First Study Queue:** Persists flashcards in SQLite sorted by lowest mastery first (`ORDER BY mastery ASC, id ASC`), auto-seeded with **6 core CS viva cards** (*Algorithms*, *Machine Learning*, *DBMS*, *Networks*, *OS*, *Cybersecurity*).
- **Security & Export Ready:** Formula-safe CSV export (`learnloop_cards.csv`), security headers (`nosniff`, `SAMEORIGIN`, `Referrer-Policy`), invalid-JSON guard, and path-traversal protection.

---

## REST API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service health check (`{"status": "ok", "service": "LearnLoop SM2"}`) |
| `GET` | `/api/cards` | Returns all cards (sorted lowest mastery first), `avg_mastery_pct`, and 30-day forgetting `curve` |
| `GET` | `/api/export/csv` | Downloads formula-safe CSV export (`learnloop_cards.csv`) |
| `POST` | `/api/cards` | Adds a new flashcard (`topic`, `front`, `back`) |
| `POST` | `/api/review` | Submits a review (`id`, `quality` `0–5`), runs SM-2 + BKT updates, and persists state |
| `DELETE` | `/api/cards/<id>` | Deletes a flashcard by ID (`400` on invalid ID, `404` if missing) |

---

## Folder Structure

```text
13_LearnLoop_SM2/
├── app/
│   ├── __init__.py          # Package marker
│   ├── engine.py            # sm2_update(), bkt_update() & forgetting_curve()
│   ├── db.py                # SQLite persistence (data/learnloop.db) + 6 seeded CS cards
│   └── server.py            # ThreadingHTTPServer, REST router, CSV export & security headers
├── static/
│   ├── index.html           # Flashcard studio & forgetting curve UI
│   ├── styles.css           # Clean styling + print layout
│   └── app.js               # Interactive review ratings, card creation & SVG curve
├── tests/
│   └── test_app.py          # Automated unit & HTTP integration tests
├── start.bat                # Windows one-click launcher
├── run.sh                   # Linux/macOS launcher
├── Dockerfile               # Container deployment config
├── requirements.txt         # Zero external dependencies note
├── .env.example             # Sample host/port configuration
├── .gitignore
├── LICENSE                  # MIT License
├── README.md                # This file
├── PROJECT_REPORT.md        # Full academic project report + 15 Viva Q&As
└── MONETIZATION.md          # Commercial pricing & pitch guide
```

---

## Quick Start

### Option 1: Windows One-Click
Double-click **`start.bat`** to start the server on `http://127.0.0.1:8113` and open your browser.

### Option 2: Manual CLI
```bash
python -m app.server --port 8113
```
Open **http://127.0.0.1:8113**.

---

## Testing

```bash
python -m unittest discover -s tests -v
```
