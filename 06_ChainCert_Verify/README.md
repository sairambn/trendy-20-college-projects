# ChainCert Verify — Blockchain Academic Certificate Verification System

> **Final-Year College Project (Blockchain / Cybersecurity / EdTech)** · Zero pip/CDN dependencies · Port `8106`

Tamper-proof academic credential ledger built with **SHA-256 hash chaining**, **binary Merkle trees**, **Proof-of-Work nonce mining**, **tamper-detection attack simulator**, and deterministic **SVG QR-style verification passes**.

## Quick Start
```bash
start.bat
# Or: python -m app.server --port 8106
```
Open **http://127.0.0.1:8106**.

## Core Features
- Hash-chained Genesis + Academic credential blocks with Proof-of-Work mining (`2`–`4` leading zeros).
- Binary Merkle Root commitment over issued certificate leaves.
- Instant verifier & SVG QR pass with SQLite verification audit log.
- Live **Tamper Attack Lab** demonstrating immediate hash/Merkle invalidation when a database record is silently modified.

## API Endpoints
`GET /api/health`, `/api/dashboard`, `/api/chain`, `/api/certificates`, `/api/verify/<id>`, `/api/qr/<id>`, `/api/logs`, `/api/export/csv` · `POST /api/issue`, `/api/tamper`, `/api/repair`, `/api/revoke`.

## Tests
`python -m unittest discover -s tests -v`
