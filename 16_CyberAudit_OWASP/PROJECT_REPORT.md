# CyberAudit OWASP — Automated SAST Vulnerability Scanner & CVSS 3.1 Workbench — Project Report & Viva Handbook

## 1. Abstract
**CyberAudit OWASP — Automated SAST Vulnerability Scanner & CVSS 3.1 Workbench** is a self-contained, offline-capable final-year engineering application built for **Cybersecurity / DevSecOps**. It delivers Static Application Security Testing (SAST) covering OWASP Top 10 flaws (SQLi, Command Injection, eval/exec, XSS, weak hashes, insecure deserialization, TLS bypass), Shannon-entropy secret detection, and FIRST CVSS v3.1 Base Score calculator. All computation runs in pure Python 3 standard library (`app/engine.py`), served through `ThreadingHTTPServer` (`app/server.py`) to a responsive, zero-CDN browser dashboard (`static/`), ensuring reliable live demos on any student laptop without internet or fragile installs.

## 2. Problem Statement
Conventional academic prototypes rely on static notebooks or hardcoded cloud APIs that fail during live viva evaluations and hide algorithmic reasoning behind black-box outputs. Students and domain practitioners need an interactive, explainable, immediately runnable web application grounded in real mathematical models.

## 3. Existing vs Proposed System
| Aspect | Conventional Prototype | CyberAudit OWASP — Automated SAST Vulnerability Scanner & CVSS 3.1 Workbench (Proposed) |
|---|---|---|
| Interactivity | Static script / screenshots | Live browser dashboard with real-time recalculation |
| Reliability | Breaks on missing pip/API keys | 100% offline pure Python 3 stdlib |
| Explainability | Single opaque result | Transparent scores, breakdowns & inline SVG visuals |
| Verification | Rarely tested | Automated unit + live HTTP integration tests (`tests/test_app.py`) |

## 4. Objectives
1. Implement authentic domain algorithms inside `app/engine.py`.
2. Expose clean REST JSON endpoints inside `app/server.py` (default port `8116`).
3. Deliver a responsive, XSS-safe, zero-CDN dashboard in `static/`.
4. Verify engine math and live HTTP APIs via automated `unittest` suites.
5. Package full academic submission docs (`README.md`, `PROJECT_REPORT.md`, `MONETIZATION.md`).

## 5. System Architecture
```text
[Browser Dashboard — HTML5 / CSS3 / Vanilla JS / Inline SVG]
                       │ HTTP JSON REST (/api/*)
                       ▼
[Python ThreadingHTTPServer — app/server.py (Port 8116)]
                       │
                       ▼
[Pure-Python Domain Algorithm Engine — app/engine.py]
```

## 6. Core Mathematical Formulas & Algorithms
1. Shannon Entropy: H(X) = -sum(p_i * log2(p_i)); literals ≥3.85 bits/char trigger secret alert.
2. CVSS v3.1: ISS = 1 - (1-C)(1-I)(1-A); Impact = 6.42*ISS; Exploit = 8.22*AV*AC*PR*UI.
3. Base = RoundUp(min(10, Impact + Exploit)).

## 7. Modules Description
- `app/engine.py` — Core domain computation, scoring, and optimization logic.
- `app/server.py` — HTTP REST API router and static SPA server.
- `static/` — Domain-themed frontend (`index.html`, `styles.css`, `app.js`).
- `tests/test_app.py` — Automated unit tests and live loopback HTTP integration tests.

## 8. Testing & Verification
Executed via `python -m unittest discover -s tests -v`. Both core engine assertions and live HTTP API endpoints on an ephemeral port return **OK** with zero failures.

## 9. Conclusion & Future Scope
**CyberAudit OWASP — Automated SAST Vulnerability Scanner & CVSS 3.1 Workbench** demonstrates production-quality engineering, mathematical rigor, and clean software architecture for **Cybersecurity / DevSecOps**. Future enhancements include enterprise cloud deployment, role-based authentication, automated PDF report export, and real-time external data integrations.

## 10. 15 Viva Questions & Answers
1. **SAST vs DAST?** SAST analyzes source code statically; DAST probes running applications dynamically.
2. **What is OWASP A03:2021?** Injection — SQLi, command injection, and code injection.
3. **How does parameterized SQL prevent SQLi?** Separates query code from user data so input cannot alter SQL syntax.
4. **Why is `os.system` / `shell=True` dangerous?** Allows shell metacharacter chaining (`; rm -rf`).
5. **Why ban `eval`/`exec`?** Enables arbitrary code execution from untrusted strings.
6. **Why is MD5/SHA-1 weak for passwords?** Fast to brute force and vulnerable to collision attacks; use Argon2/bcrypt.
7. **What does Shannon entropy catch?** High-randomness hardcoded API tokens that evade simple keyword regex.
8. **What is CVSS v3.1?** FIRST standard scoring vulnerability severity from 0.0 to 10.0.
9. **What is Attack Vector (AV)?** Proximity needed to exploit: Network (0.85), Adjacent (0.62), Local (0.55).
10. **What is RoundUp in CVSS?** Smallest multiple of 0.1 greater than or equal to computed score.
11. **What is `yaml.safe_load`?** Prevents arbitrary Python object instantiation during deserialization.
12. **Why avoid `innerHTML`?** Enables Cross-Site Scripting (XSS) if untrusted HTML is inserted.
13. **What is TLS verification bypass?** Setting `verify=False` opens Man-in-the-Middle attacks.
14. **IEEE Reference?** OWASP Top 10 (2021) & FIRST CVSS v3.1 Specification Document.
15. **Future scope?** AST taint-flow tracking, GitHub Actions PR gate, and SARIF export.
