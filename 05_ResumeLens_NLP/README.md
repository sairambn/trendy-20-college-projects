# ResumeLens NLP — Semantic Resume–Job Matching & Skill-Gap Analyzer

> A complete, 100% offline, zero-dependency final-year project built with **Python 3 Standard Library**, **SQLite**, **vanilla HTML/CSS/JS**, and **bespoke SVG data visualizations**.

![Theme: Modern Editorial Light](#FAF9F6 Ivory · #1D4ED8 Royal Cobalt · #059669 Emerald · #DC2626 Coral)

---

## Project Overview

| Attribute | Details |
| :--- | :--- |
| **Title** | ResumeLens NLP — Semantic Resume–Job Matching & Skill-Gap Analyzer |
| **Domain / Niche** | Natural Language Processing · CareerTech · Applied AI/ML |
| **Ideal Departments** | B.Tech CSE, AI&DS, IT, MCA, MBA (HR / Business Analytics) |
| **Default Port** | `8105` (configurable via `--port` or `PORT`) |
| **Dependencies** | **Zero** external `pip` packages or CDN assets (100% offline) |
| **Database** | SQLite 3 (`data/resumelens.db`, WAL mode, auto-seeded on first boot) |
| **Suggested Price Tier** | ₹9,000 – ₹14,000 (Project Centre complete package) |

---

## Key Features

1. **Multi-Stage NLP Preprocessing Pipeline (`app/engine.py`)**
   - Unicode normalization, URL/email scrubbing, symbol-preserving regex tokenization (`C++`, `C#`, `.NET`, `Node.js`, `CI/CD`)
   - Custom English + recruitment-domain stopword filtering
   - Deterministic Porter-inspired suffix stemmer
   - Combined **unigram + bigram** feature extraction
2. **Real TF-IDF Vectorizer & Exact Cosine Similarity Engine**
   - Smoothed IDF across the live corpus (resume + job descriptions)
   - Sublinear L2-normalized TF-IDF vectors: `tf = 1 + ln(count)`
   - Exact cosine similarity clamped to `[0.0, 1.0]` with top shared & missing weighted keyphrases
3. **Structured Skill Taxonomy & Synonym Normalization**
   - **8 curated categories**: Languages, Frameworks & Libraries, Cloud & DevOps, Data & AI/ML, Databases & Storage, Security & Compliance, Tools & Platforms, Soft Skills & Product
   - **140+ canonical skills** & **100+ synonym aliases** (`k8s → kubernetes`, `postgres → postgresql`, `js → javascript`, `reactjs → react`, `nlp → natural language processing`, `pentesting → penetration testing`)
   - Required vs. Preferred JD section splitting with weighted coverage percentage
4. **ATS Readiness & STAR Bullet Impact Scorer**
   - Contact completeness (email, phone, LinkedIn/GitHub/portfolio)
   - Core section detection, word-count sweet spot (`250–850` words), Flesch Reading Ease approximation
   - Bullet-by-bullet **STAR evaluation**: strong action verbs vs. weak phrases (`worked on`, `helped`, `responsible for`), quantified metric extraction (`%`, `₹`, `$`, `x`, scale/latency), and actionable rewrite tips
5. **Composite Match Score & Personalized Upskilling Roadmap**
   - Transparent formula: `0.42 × Skill Coverage + 0.28 × TF-IDF Similarity + 0.18 × ATS Readiness + 0.12 × STAR Impact`
   - Prioritized learning milestones (`Critical`, `High`, `Medium`) with difficulty, estimated hours, and hands-on mini-project ideas
6. **Batch Candidate Ranker**
   - Rank every resume in the library against any single JD using shared corpus IDF
   - Interactive stacked weighted SVG comparison bars and sortable leaderboard table
7. **Editorial Light Multi-Tab SPA (`static/`)**
   - Overview Dashboard (KPIs, SVG Score Distribution histogram, SVG Top Skill Gaps bar chart, Tier Breakdown, Recent Runs)
   - Live Resume–JD Analyzer (animated SVG Radial Score Ring, filterable Skill Chips, TF-IDF Keyphrases, ATS Checklist, STAR Heatmap, Upskilling Roadmap)
   - Batch Candidate Ranker
   - Job Descriptions CRUD & Resume Library CRUD
   - History Search, CSV Export (with formula-injection protection), JSON Export, Print-Ready Feedback Report, and Live Taxonomy Explorer

---

## Quick Start

### Windows
```bat
start.bat
```
Or via terminal:
```powershell
python app\server.py --port 8105
```

### Linux / macOS
```bash
chmod +x run.sh
./run.sh
```

### Docker
```bash
docker build -t resumelens-nlp .
docker run -p 8105:8105 resumelens-nlp
```

Open **http://127.0.0.1:8105** in any modern browser. On first boot, SQLite automatically seeds **4 Job Descriptions**, **6 Candidate Resumes**, and **10 real pre-computed match evaluations**.

---

## Project Structure

```text
05_ResumeLens_NLP/
├── app/
│   ├── __init__.py          # Package metadata & version
│   ├── engine.py            # NLP pipeline, TF-IDF, cosine, skill extractor, ATS, STAR, roadmap
│   ├── db.py                # SQLite schema, realistic seed data, CRUD, dashboard aggregations
│   └── server.py            # Pure stdlib ThreadingHTTPServer REST API + static file server
├── static/
│   ├── index.html           # Editorial light SPA shell & bespoke SVG brand mark
│   ├── styles.css           # Ivory/Cobalt/Emerald/Coral design system & print CSS
│   └── app.js               # XSS-safe vanilla JS SPA + SVG charts + modal CRUD
├── tests/
│   └── test_app.py          # Full unit & HTTP API integration test suite
├── data/                    # Auto-created SQLite database directory (resumelens.db)
├── start.bat                # Windows one-click launcher
├── run.sh                   # POSIX launcher
├── Dockerfile               # Container definition (python:3.12-slim)
├── requirements.txt         # Zero external dependencies note
├── .env.example             # Sample runtime environment config
├── .gitignore
├── LICENSE                  # MIT License
├── README.md
├── PROJECT_REPORT.md        # Complete university report + math + 15 Viva Q&As
└── MONETIZATION.md          # Pricing strategy & commercialization roadmap
```

---

## REST API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service status, version, taxonomy skill count |
| `GET` | `/api/dashboard` | KPIs, score distribution, top skill gaps, tier breakdown |
| `GET` | `/api/taxonomy` | Full curated skill taxonomy & sample synonyms |
| `GET` | `/api/jobs` | List all job descriptions |
| `POST` | `/api/jobs` | Create a job description (auto-extracts skills) |
| `GET` | `/api/jobs/<id>` | Get a single job description |
| `PUT` | `/api/jobs/<id>` | Update a job description |
| `DELETE` | `/api/jobs/<id>` | Delete a job description |
| `GET` | `/api/resumes` | List all candidate resumes |
| `POST` | `/api/resumes` | Create a resume (auto-extracts skills & word count) |
| `GET` | `/api/resumes/<id>` | Get a single resume |
| `PUT` | `/api/resumes/<id>` | Update a resume |
| `DELETE` | `/api/resumes/<id>` | Delete a resume |
| `POST` | `/api/analyze` | Run live match analysis (saved IDs or raw pasted text) |
| `GET` | `/api/rank/<job_id>` | Batch rank all resumes against a target JD |
| `GET` | `/api/analyses` | List saved historical analyses (`?job_id=` optional) |
| `GET` | `/api/analyses/<id>` | Fetch full JSON analysis payload |
| `DELETE` | `/api/analyses/<id>` | Delete a saved analysis |
| `GET` | `/api/export/csv` | Download formula-safe CSV report (`?job_id=` optional) |

---

## Running Tests

```bash
python -m unittest discover -s tests -v
```

---

## Security & Quality Notes

- **Zero External Dependencies**: No CDN scripts, no remote web fonts, no API keys required.
- **XSS Prevention**: Every dynamic string rendered in the browser passes through `escapeHtml()`.
- **Strict CSP & Security Headers**: `Content-Security-Policy: script-src 'self'`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`.
- **SQL Injection Safety**: All SQLite queries use parameterized placeholders (`?`).
- **CSV Formula Injection Protection**: Exported cells starting with `=`, `+`, `-`, `@` are neutralized with a leading `'`.
- **Path Traversal Guard**: Static file resolution enforces containment inside `static/`.

---

## License

MIT — see [LICENSE](LICENSE).
