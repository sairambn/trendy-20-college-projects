"""StockIQ Forecast — EOQ, Safety Stock, Reorder Point, Holt Smoothing & ABC-XYZ Engine."""
from __future__ import annotations
import math
from typing import Any

def analyze_sku(sku: dict[str, Any]) -> dict[str, Any]:
    annual_demand = max(12.0, float(sku["annual_demand"]))
    order_cost = max(10.0, float(sku.get("order_cost_inr", 500)))
    holding_cost = max(1.0, float(sku.get("holding_cost_inr", 40)))
    lead_days = max(1.0, float(sku.get("lead_days", 7)))
    unit_cost = max(1.0, float(sku.get("unit_cost_inr", 250)))
    on_hand = max(0.0, float(sku.get("on_hand", 0)))
    demand_cv = max(0.05, float(sku.get("demand_cv", 0.2)))  # coeff of variation
    z = 1.65  # 95% service level

    eoq = round(math.sqrt((2.0 * annual_demand * order_cost) / holding_cost), 1)
    daily_d = annual_demand / 365.0
    sigma_d = daily_d * demand_cv
    safety_stock = round(z * sigma_d * math.sqrt(lead_days), 1)
    rop = round(daily_d * lead_days + safety_stock, 1)
    annual_val = annual_demand * unit_cost
    xyz = "X" if demand_cv < 0.2 else "Y" if demand_cv < 0.4 else "Z"
    status = "REORDER_NOW" if on_hand <= rop else "EXCESS" if on_hand > rop + eoq * 1.4 else "HEALTHY"
    return {
        **sku, "eoq": eoq, "safety_stock": safety_stock, "reorder_point": rop,
        "annual_value_inr": round(annual_val, 0), "xyz": xyz, "status": status,
        "days_of_cover": round(on_hand / max(daily_d, 0.01), 1),
    }

def classify_abc_xyz(skus: list[dict[str, Any]]) -> list[dict[str, Any]]:
    analyzed = [analyze_sku(s) for s in skus]
    analyzed.sort(key=lambda x: x["annual_value_inr"], reverse=True)
    total_val = max(1.0, sum(x["annual_value_inr"] for x in analyzed))
    cum = 0.0
    for x in analyzed:
        cum += x["annual_value_inr"] / total_val
        x["abc"] = "A" if cum <= 0.70 else "B" if cum <= 0.90 else "C"
        x["matrix_class"] = f"{x['abc']}{x['xyz']}"
    return analyzed

def exp_smoothing_forecast(history: list[float], alpha: float = 0.35, horizon: int = 4) -> dict[str, Any]:
    if not history: return {"fitted": [], "forecast": [], "mape_pct": 0.0}
    level = float(history[0]); fitted = [round(level, 1)]; ape = []
    for actual in history[1:]:
        pred = level
        fitted.append(round(pred, 1))
        if actual > 0: ape.append(abs(actual - pred) / actual)
        level = alpha * actual + (1.0 - alpha) * level
    forecast = [round(level, 1) for _ in range(horizon)]
    mape = round((sum(ape) / max(len(ape), 1)) * 100.0, 2)
    return {"fitted": fitted, "forecast": forecast, "mape_pct": mape}
