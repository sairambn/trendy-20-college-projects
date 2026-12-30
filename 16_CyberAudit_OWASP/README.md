# CyberAudit OWASP — Automated SAST Vulnerability Scanner & CVSS 3.1 Workbench

> **Final-Year College Project (Cybersecurity / DevSecOps)** · Zero external pip/CDN dependencies · Runs 100% offline · Default port `8116`

## Overview
Static Application Security Testing (SAST) covering OWASP Top 10 flaws (SQLi, Command Injection, eval/exec, XSS, weak hashes, insecure deserialization, TLS bypass), Shannon-entropy secret detection, and FIRST CVSS v3.1 Base Score calculator.

## Quick Start
```bash
start.bat
# Or manually (Python 3.10+)
python -m app.server --port 8116
```
Open **http://127.0.0.1:8116**.

## Testing (Unit + Live HTTP Integration)
```bash
python -m unittest discover -s tests -v
```

## Documentation
- `PROJECT_REPORT.md` — Complete university report + 15 Viva Q&As
- `MONETIZATION.md` — Project Centre pricing & pitch playbook
