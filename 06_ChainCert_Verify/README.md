# ChainCert Verify — Blockchain Academic Certificate Verification System

> **Final-Year College Project (Blockchain / Cybersecurity / EdTech)** · Zero external pip/CDN dependencies · Runs 100% offline · Default port `8106`

## Overview
**ChainCert Verify** is a tamper-evident university credential ledger built with **SHA-256 hash chaining**, **binary Merkle trees**, **Proof-of-Work (PoW) nonce mining**, deterministic **SVG QR-style verification passes**, and a live **Tamper-Detection Attack Lab** that demonstrates immediate integrity failure when a database record is altered silently.

## Key Features
- Genesis block + hash-chained credential blocks with adjustable PoW difficulty (`2`–`4` leading zeros).
- Canonical JSON serialization ensuring deterministic SHA-256 leaf digests.
- Binary Merkle tree root calculation over all certificates inside each block.
- Live Block Explorer, instant ID verifier, SVG QR pass generator, and audit log table.
- One-click **Tamper Attack Simulator** (modifies stored CGPA in SQLite without re-mining) + **Restore Authentic CGPA**.
- CSV ledger export & clean REST API.

## Quick Start
```bash
start.bat
# Or manually (Python 3.10+)
python -m app.server --port 8106
```
Open **http://127.0.0.1:8106**.

## REST API
| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Service status |
| GET | `/api/dashboard` | KPIs, chain validity & issued certificates |
| GET | `/api/chain` | Full blocks with Merkle roots & validation flags |
| GET | `/api/certificates` | List all academic certificates |
| GET | `/api/verify/<id>` | Verify certificate leaf, Merkle root & block link |
| GET | `/api/qr/<id>` | Deterministic 21×21 QR-style matrix |
| GET | `/api/logs` | Recent verification audit trail |
| GET | `/api/export/csv` | Export ledger as CSV |
| POST | `/api/issue` | Compute Merkle root & mine a new credential block |
| POST | `/api/tamper` | Simulate silent SQLite CGPA tampering |
| POST | `/api/repair` | Restore original seeded CGPA for demo reset |
| POST | `/api/revoke` | Mark a credential as revoked without deleting history |

## Testing
```bash
python -m unittest discover -s tests -v
```
