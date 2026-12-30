"""HireFair ATS — Responsible AI Bias Audit (4/5ths Rule) & Inclusive JD Checker."""
from __future__ import annotations
import re
from typing import Any

BIASED_WORDS = {
    "ninja": "specialist", "rockstar": "high-performing engineer", "guru": "subject-matter expert",
    "young and energetic": "motivated and adaptable", "aggressive": "ambitious",
    "dominant": "effective", "native speaker": "fluent communicator", "manpower": "workforce",
    "he/she": "they", "digital native": "tech-proficient", "fearless": "resilient",
}

def audit_jd(text: str) -> dict[str, Any]:
    raw = text or ""
    hits = []
    for term, alt in BIASED_WORDS.items():
        if re.search(re.escape(term), raw, re.IGNORECASE):
            hits.append({"term": term, "suggestion": alt})
    score = max(10, 100 - len(hits) * 14)
    return {"inclusivity_score": score, "flags": hits, "flag_count": len(hits)}

def disparate_impact_audit(groups: list[dict[str, Any]]) -> dict[str, Any]:
    """EEOC 4/5ths (80%) rule: min_rate / max_rate >= 0.80 => PASS."""
    rates = []
    for g in groups:
        apps = max(1, int(g.get("applicants", 1)))
        sel = max(0, int(g.get("selected", 0)))
        rates.append({"group": g["group"], "applicants": apps, "selected": sel, "rate_pct": round((sel / apps) * 100.0, 1)})
    max_r = max((r["rate_pct"] for r in rates), default=0.0)
    min_r = min((r["rate_pct"] for r in rates), default=0.0)
    di_ratio = round(min_r / max(max_r, 0.01), 2) if max_r > 0 else 1.0
    return {"groups": rates, "disparate_impact_ratio": di_ratio, "passes_four_fifths": di_ratio >= 0.80, "verdict": "FAIR (PASSES 4/5ths)" if di_ratio >= 0.80 else "BIAS ALERT (< 0.80 RATIO)"}
