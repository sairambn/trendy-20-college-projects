"""CyberAudit OWASP — Static SAST Scanner, Shannon Secret Entropy & CVSS 3.1 Engine."""
from __future__ import annotations
import math, re
from collections import Counter
from typing import Any

SAST_RULES = [
    ("SQL_INJECTION", "A03:2021", "CRITICAL", 9.8, r"(execute|cursor\.execute|query)\s*\(\s*f?['\"][^'\"]*(\+|%s|\{)", "Use parameterized queries (`?` placeholders) instead of string concatenation/f-strings."),
    ("CMD_INJECTION", "A03:2021", "CRITICAL", 9.4, r"os\.system\(|subprocess\.(Popen|call|run)\([^)]*shell\s*=\s*True", "Avoid `shell=True` / `os.system`; pass argument list safely."),
    ("CODE_EXEC", "A03:2021", "HIGH", 8.8, r"\b(eval|exec)\s*\(", "Eliminate dynamic `eval`/`exec`; use `ast.literal_eval` or strict parsing."),
    ("XSS_INNERHTML", "A03:2021", "HIGH", 7.4, r"\.innerHTML\s*=|document\.write\(|dangerouslySetInnerHTML", "Sanitize/escape untrusted strings or use `textContent`."),
    ("WEAK_HASH", "A02:2021", "MEDIUM", 5.9, r"hashlib\.(md5|sha1)\(", "Use SHA-256/SHA-3 or Argon2/bcrypt for passwords."),
    ("INSECURE_DESER", "A08:2021", "HIGH", 8.1, r"pickle\.loads?\(|yaml\.load\(", "Use JSON or `yaml.safe_load()` instead of unsafe deserializers."),
    ("HARDCODED_SECRET", "A07:2021", "HIGH", 7.8, r"(api[_-]?key|secret|password|token)\s*[:=]\s*['\"][A-Za-z0-9_+/=-]{10,}['\"]", "Move secrets to environment variables / vault; rotate exposed keys."),
    ("TLS_BYPASS", "A02:2021", "MEDIUM", 6.5, r"verify\s*=\s*False|rejectUnauthorized\s*:\s*false", "Never disable TLS certificate verification in production."),
]

def shannon_entropy(s: str) -> float:
    if not s: return 0.0
    c = Counter(s); n = len(s)
    return -sum((v / n) * math.log2(v / n) for v in c.values())

def scan_code(code: str) -> dict[str, Any]:
    lines = (code or "").splitlines()
    findings = []
    for idx, line in enumerate(lines, start=1):
        for rid, owasp, sev, cvss, pat, fix in SAST_RULES:
            if re.search(pat, line, re.IGNORECASE):
                findings.append({"line": idx, "rule": rid, "owasp": owasp, "severity": sev, "cvss": cvss, "code": line.strip()[:120], "fix": fix})
        # High-entropy string literal secret check
        for m in re.finditer(r"['\"]([A-Za-z0-9+/=_-]{20,})['\"]", line):
            tok = m.group(1); ent = shannon_entropy(tok)
            if ent >= 3.85 and not any(f["line"] == idx and f["rule"] == "HARDCODED_SECRET" for f in findings):
                findings.append({"line": idx, "rule": "HIGH_ENTROPY_SECRET", "owasp": "A07:2021", "severity": "MEDIUM", "cvss": 6.2, "code": line.strip()[:120], "fix": f"High-entropy literal ({ent:.2f} bits/char) detected — verify it is not an API key."})
    penalty = sum(f["cvss"] * 2.8 for f in findings)
    score = max(0, min(100, round(100 - penalty)))
    grade = "A" if score >= 85 else "B" if score >= 70 else "C" if score >= 50 else "D" if score >= 30 else "F"
    return {"lines_scanned": len(lines), "finding_count": len(findings), "security_score": score, "grade": grade, "findings": findings}

def cvss31_score(av: float = 0.85, ac: float = 0.77, pr: float = 0.85, ui: float = 0.85, c: float = 0.56, i: float = 0.56, a: float = 0.56) -> dict[str, Any]:
    """Official FIRST CVSS v3.1 Base Score formula (unchanged scope)."""
    iss = 1.0 - ((1.0 - c) * (1.0 - i) * (1.0 - a))
    impact = 6.42 * iss
    exploit = 8.22 * av * ac * pr * ui
    if impact <= 0: base = 0.0
    else: base = math.ceil(min(10.0, impact + exploit) * 10.0) / 10.0
    sev = "CRITICAL" if base >= 9.0 else "HIGH" if base >= 7.0 else "MEDIUM" if base >= 4.0 else "LOW" if base > 0 else "NONE"
    return {"base_score": base, "severity": sev, "impact": round(impact, 2), "exploitability": round(exploit, 2)}
