"""LearnLoop SM2 — SuperMemo-2 Spaced Repetition & Bayesian Knowledge Tracing Engine."""
from __future__ import annotations
import math
from typing import Any

def sm2_update(reps: int, interval_days: float, ease: float, quality: int) -> dict[str, Any]:
    """Authentic SM-2 algorithm (Wozniak, 1987). quality in [0..5]."""
    q = max(0, min(5, int(quality)))
    ef = float(ease)
    if q < 3:
        new_reps = 0
        new_interval = 1
    else:
        if reps == 0: new_interval = 1
        elif reps == 1: new_interval = 6
        else: new_interval = round(interval_days * ef)
        new_reps = reps + 1
    new_ef = round(max(1.3, ef + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))), 2)
    return {"reps": new_reps, "interval_days": max(1, int(new_interval)), "ease": new_ef}

def bkt_update(p_know: float, correct: bool, p_transit: float = 0.15, p_slip: float = 0.1, p_guess: float = 0.2) -> float:
    """Bayesian Knowledge Tracing (Corbett & Anderson, 1995)."""
    p = max(0.01, min(0.99, float(p_know)))
    if correct:
        num = p * (1.0 - p_slip)
        den = num + (1.0 - p) * p_guess
    else:
        num = p * p_slip
        den = num + (1.0 - p) * (1.0 - p_guess)
    post = num / max(den, 1e-6)
    nxt = post + (1.0 - post) * p_transit
    return round(max(0.01, min(0.99, nxt)), 3)

def forgetting_curve(stability_days: float, days: int = 30) -> list[dict[str, float]]:
    """Ebbinghaus retention curve R(t) = exp(-t / S)."""
    s = max(1.0, float(stability_days))
    return [{"day": d, "retention_pct": round(math.exp(-d / s) * 100.0, 1)} for d in range(0, days + 1, 2)]
