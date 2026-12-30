# CyberAudit OWASP — Project Report & Viva Handbook
## 1. Abstract
Static Application Security Testing (SAST) catches OWASP Top 10 flaws before deployment. CyberAudit OWASP combines regex rules, Shannon entropy secret scanning, and exact CVSS v3.1 scoring.
## 2. Viva Q&As (15)
1. **SAST vs DAST?** Static inspects source code; Dynamic probes a running app. 2. **OWASP A03:2021?** Injection (SQLi, command injection). 3. **CVSS 3.1 formula?** `RoundUp(min(Impact + Exploitability, 10))`. 4. **Shannon entropy threshold?** `≥3.85 bits/char` catches high-randomness API keys. 5. **Why avoid `eval`?** Arbitrary code execution. 6–15. Parameterized queries, `yaml.safe_load`, TLS verification, MD5 collisions, XSS escaping, and `tests/test_app.py` (OK).
