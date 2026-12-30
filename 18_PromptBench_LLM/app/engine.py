"""PromptBench LLM — Token Cost Profiler, ROUGE/N-gram Overlap & Groundedness Rubric."""
from __future__ import annotations
import math, re
from collections import Counter
from typing import Any

MODELS = [
    {"name": "Fast Tier (Flash)", "in_per_1m_usd": 0.10, "out_per_1m_usd": 0.40},
    {"name": "Balanced Tier (Pro)", "in_per_1m_usd": 1.25, "out_per_1m_usd": 5.00},
    {"name": "Reasoning Tier (Flagship)", "in_per_1m_usd": 3.00, "out_per_1m_usd": 15.00},
]

def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", (text or "").lower())

def estimate_tokens(text: str) -> int:
    return max(1, math.ceil(len(text or "") / 3.9))

def evaluate_response(prompt: str, context: str, response: str, expected: str) -> dict[str, Any]:
    in_tok = estimate_tokens(prompt) + estimate_tokens(context)
    out_tok = estimate_tokens(response)
    r_tok, e_tok, c_tok = _tokens(response), _tokens(expected), set(_tokens(context))
    # ROUGE-1 F1 overlap against expected answer
    rc, ec = Counter(r_tok), Counter(e_tok)
    overlap = sum((rc & ec).values())
    prec = overlap / max(len(r_tok), 1)
    rec = overlap / max(len(e_tok), 1)
    rouge1_f1 = round((2 * prec * rec / max(prec + rec, 1e-6)) * 100.0, 1)
    # Groundedness (% of response content words present in source context)
    stop = {"the","a","an","is","are","of","to","in","and","or","for","on","with","as","by","that","this","it"}
    content = [w for w in r_tok if w not in stop and len(w) > 2]
    grounded_pct = round((sum(1 for w in content if w in c_tok) / max(len(content), 1)) * 100.0, 1)
    hallucination_risk = round(max(0.0, 100.0 - grounded_pct), 1)
    rubric_score = round(0.55 * rouge1_f1 + 0.45 * grounded_pct, 1)
    costs = [{"model": m["name"], "per_1k_calls_usd": round(((in_tok * m["in_per_1m_usd"] + out_tok * m["out_per_1m_usd"]) / 1_000_000) * 1000, 4)} for m in MODELS]
    return {"input_tokens": in_tok, "output_tokens": out_tok, "rouge1_f1_pct": rouge1_f1, "groundedness_pct": grounded_pct, "hallucination_risk_pct": hallucination_risk, "rubric_score": rubric_score, "costs": costs}
