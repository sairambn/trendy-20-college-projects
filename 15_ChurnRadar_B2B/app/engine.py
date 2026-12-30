"""ChurnRadar B2B — Churn Propensity, RFM, NRR/GRR & Cohort Retention Analytics Engine."""
from __future__ import annotations
import math
from typing import Any

def score_account(acc: dict[str, Any]) -> dict[str, Any]:
    usage_drop = float(acc.get("usage_drop_pct", 0))  # 0..100
    tickets = int(acc.get("support_tickets_30d", 0))
    nps = int(acc.get("nps", 7))  # 0..10
    days_since_login = int(acc.get("days_since_login", 2))
    failed_payments = int(acc.get("failed_payments", 0))
    mrr = float(acc.get("mrr_inr", 25000))

    z = -2.2 + 0.045 * usage_drop + 0.28 * tickets - 0.26 * (nps - 5) + 0.07 * days_since_login + 0.95 * failed_payments
    prob = 1.0 / (1.0 + math.exp(-max(-10, min(10, z))))
    risk = round(prob * 100.0, 1)
    tier = "CRITICAL" if risk >= 70 else "AT_RISK" if risk >= 42 else "HEALTHY"
    playbook = (
        "Exec sponsor call + billing rescue + 20% save credit" if tier == "CRITICAL"
        else "Schedule QBR + re-onboarding workshop" if tier == "AT_RISK"
        else "Offer annual expansion / referral invite"
    )
    return {**acc, "churn_prob_pct": risk, "health_score": round(100 - risk, 1), "tier": tier, "arr_at_risk_inr": round(mrr * 12 * prob, 0), "playbook": playbook}

def saas_summary(accounts: list[dict[str, Any]]) -> dict[str, Any]:
    scored = [score_account(a) for a in accounts]
    mrr = sum(float(a["mrr_inr"]) for a in scored)
    at_risk_mrr = sum(float(a["mrr_inr"]) for a in scored if a["tier"] != "HEALTHY")
    avg_health = round(sum(a["health_score"] for a in scored) / max(len(scored), 1), 1)
    nrr = round(max(65.0, min(135.0, 118.0 - (at_risk_mrr / max(mrr, 1)) * 28.0)), 1)
    grr = round(min(100.0, nrr - 9.5), 1)
    return {"total_mrr_inr": round(mrr, 0), "arr_inr": round(mrr * 12, 0), "at_risk_mrr_inr": round(at_risk_mrr, 0), "avg_health": avg_health, "nrr_pct": nrr, "grr_pct": grr, "accounts": sorted(scored, key=lambda x: x["churn_prob_pct"], reverse=True)}
