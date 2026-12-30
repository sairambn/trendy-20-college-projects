# PhishGuard XAI — Real-Time Phishing URL, Email & Homograph Attack Detection System

> **Final-Year College Project (Cybersecurity / AI-ML)** · Zero external pip/CDN dependencies · Runs 100% offline · Default port `8102`

## Overview
**PhishGuard XAI** is an explainable, real-time Security Operations Center (SOC) workbench that detects phishing URLs, Unicode IDN homograph attacks, brand typosquatting, DGA/obfuscated domains, and social-engineering email/SMS smishing lures. Every scan returns a calibrated **0–100 risk score**, verdict (`Safe` / `Suspicious` / `Phishing` / `Critical`), **per-feature XAI attribution bars**, **MITRE ATT&CK technique tags** (`T1566.001`, `T1566.002`), and concrete analyst remediation steps.

## Key Features
- **20+ Lexical & Structural URL Features**: length, subdomain depth, IP-host detection, `@` redirect obfuscation, double-slash redirects, punycode (`xn--`), risky TLDs, shorteners, port anomalies, and percent-encoding ratio.
- **Unicode Homograph & Brand-Spoof Engine**: confusable skeleton mapping (Cyrillic/Greek lookalikes → ASCII) + Levenshtein edit-distance typosquatting against 35+ targeted global & Indian brands (PayPal, Google, Microsoft, Apple, Amazon, SBI, HDFC, ICICI, etc.).
- **Shannon Entropy Analyzer**: quantifies randomness across domain, path, and query strings to flag obfuscated or DGA URLs.
- **Email & Smishing Analyzer**: detects sender/Reply-To domain mismatches, urgency/fear triggers, credential/OTP harvesting phrases, and embedded suspicious URLs.
- **SQLite SOC Persistence & Rules Engine**: full scan history, allowlist/blocklist rule management, benchmark evaluation metrics (Precision, Recall, F1, Accuracy), and CSV export.

## Quick Start
```bash
# Windows (double-click or terminal)
start.bat

# Or manually (Python 3.10+)
python -m app.server --port 8102
```
Open **http://127.0.0.1:8102** in your browser.

## REST API
| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Service status & database path |
| GET | `/api/dashboard` | Summary KPIs, verdict distribution & recent scans |
| POST | `/api/scan/url` | Analyze URL & store scan result |
| POST | `/api/scan/email` | Analyze email/SMS text, headers & embedded links |
| GET | `/api/scans` | List scan history with filters |
| GET / DELETE | `/api/scans/<id>` | Inspect or delete a scan record |
| GET / POST / DELETE | `/api/rules` | Manage allowlist/blocklist rules |
| GET | `/api/benchmark` | Confusion matrix & Precision/Recall/F1 on labeled seeds |
| GET | `/api/export/csv` | Download formula-safe CSV audit log |

## Project Structure
```text
02_PhishGuard_XAI/
├── app/
│   ├── __init__.py
│   ├── db.py           # SQLite schema (scans, rules) & 16 labeled seeds
│   ├── engine.py       # Homograph, Levenshtein, Shannon entropy & XAI scorer
│   └── server.py       # ThreadingHTTPServer REST API + static file server
├── static/
│   ├── index.html      # Multi-tab SOC workbench SPA
│   ├── styles.css      # Dark terminal theme (#0A0F1A / #22D3EE)
│   └── app.js          # SVG gauge, charts, scanner UI & XSS-safe rendering
├── tests/test_app.py   # Automated unit & live HTTP integration tests
├── start.bat / run.sh / Dockerfile / requirements.txt
├── PROJECT_REPORT.md   # Full college report + 15 Viva Q&As
└── MONETIZATION.md     # Project Centre pricing & pitch guide
```

## Running Tests
```bash
python -m unittest discover -s tests -v
```

## License
MIT License — see `LICENSE`.
