"""LegalMind ClauseAI — Contract Risk Analyzer & Compliance Clause Auditor."""
from __future__ import annotations
import re
from typing import Any

RULES = [
    ("UNCAPPED_LIABILITY", "HIGH", 28, r"unlimited liability|without limit|notwithstanding.*cap|liable for all.*damages", "Liability appears uncapped. Negotiate a cap equal to 12 months of fees paid."),
    ("AUTO_RENEWAL", "MEDIUM", 14, r"automatically renew|auto-renew|evergreen renewal|renew for successive", "Auto-renewal lock-in detected. Add a 30-day opt-out notice window or mutual renewal."),
    ("BROAD_INDEMNITY", "HIGH", 22, r"indemnif(y|ies|ication).*hold harmless|defend and indemnify.*any and all", "Broad one-sided indemnity obligation. Narrow to third-party IP/gross negligence claims."),
    ("IP_ASSIGNMENT", "HIGH", 24, r"assigns? all right, title,? and interest|work made for hire|sole and exclusive property", "Aggressive IP assignment clause. Carve out pre-existing/background IP explicitly."),
    ("NON_COMPETE", "HIGH", 20, r"shall not compete|non-compete|restrict.*similar business|restraint of trade", "Restrictive non-compete covenant. Narrow duration (≤6 mo) and geographic scope."),
    ("UNILATERAL_TERMINATION", "MEDIUM", 14, r"terminate.*without cause|sole discretion.*terminate|immediate termination without notice", "One-sided termination without cause. Require mutual notice period (≥30 days)."),
    ("MANDATORY_ARBITRATION", "LOW", 8, r"binding arbitration|waive.*jury trial|class action waiver", "Dispute resolution forces arbitration / jury waiver. Verify governing law & venue."),
    ("DATA_SHARING", "MEDIUM", 14, r"share.*third parties|sell.*personal data|perpetual.*license.*content", "Broad data/content usage rights. Restrict strictly to service delivery + DPDP/GDPR terms."),
    ("PAYMENT_PENALTY", "LOW", 8, r"late fee|interest of \d+% per month|liquidated damages", "Financial penalty terms present. Verify grace period and reasonable interest rate."),
    ("CONFIDENTIALITY", "POSITIVE", -6, r"confidential information|non-disclosure|nda|keep.*strictly confidential", "Positive: Confidentiality / NDA protection clause detected."),
]

TEMPLATES = {
    "mutual_nda": "MUTUAL NON-DISCLOSURE AGREEMENT\n\nBoth parties agree to keep all Confidential Information strictly confidential for 3 years. Either party may terminate upon 30 days written notice. Aggregate liability is capped at direct damages only. Governed by the laws of India.",
    "balanced_msa": "MASTER SERVICES AGREEMENT\n\nProvider retains ownership of all pre-existing IP. Client receives a license to deliverables upon payment. Total liability of either party shall not exceed 12 months of fees paid. Either party may terminate with 30 days notice. Confidential information shall remain strictly protected.",
}

def analyze_contract(text: str) -> dict[str, Any]:
    raw = (text or "").strip()
    findings = []
    risk = 0
    for code, sev, wt, pat, rec in RULES:
        hits = list(re.finditer(pat, raw, flags=re.IGNORECASE))
        if hits:
            m = hits[0]
            s = max(0, m.start() - 40); e = min(len(raw), m.end() + 60)
            snippet = raw[s:e].replace("\n", " ").strip()
            risk += wt
            findings.append({"code": code, "severity": sev, "weight": wt, "excerpt": snippet, "recommendation": rec, "matches": len(hits)})
    score = max(0, min(100, risk))
    grade = "CRITICAL" if score >= 65 else "HIGH RISK" if score >= 40 else "MODERATE" if score >= 20 else "LOW RISK"
    missing = []
    if not re.search(r"confidential|non-disclosure", raw, re.I): missing.append("Confidentiality / NDA clause")
    if not re.search(r"cap|shall not exceed|limit of liability", raw, re.I): missing.append("Liability cap clause")
    if not re.search(r"governing law|jurisdiction", raw, re.I): missing.append("Governing law & jurisdiction")
    if not re.search(r"termination|notice", raw, re.I): missing.append("Termination notice clause")
    return {"risk_score": score, "grade": grade, "word_count": len(raw.split()), "findings": findings, "missing_protections": missing, "templates": list(TEMPLATES.keys())}
