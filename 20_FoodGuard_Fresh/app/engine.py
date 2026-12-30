"""FoodGuard Fresh — Arrhenius/Q10 Cold-Chain Shelf-Life & Menu Engineering Matrix Engine."""
from __future__ import annotations
from typing import Any

ITEMS = {
    "Fresh Milk": {"ref_temp_c": 4.0, "base_life_days": 7.0, "q10": 2.4},
    "Chicken Fillet": {"ref_temp_c": 2.0, "base_life_days": 4.0, "q10": 2.8},
    "Leafy Greens": {"ref_temp_c": 4.0, "base_life_days": 6.0, "q10": 2.1},
    "Strawberries": {"ref_temp_c": 2.0, "base_life_days": 5.0, "q10": 2.5},
    "Paneer Block": {"ref_temp_c": 4.0, "base_life_days": 6.0, "q10": 2.3},
}

MENU_SEEDS = [
    {"name": "Tandoori Paneer Bowl", "cost_inr": 95, "price_inr": 290, "sold": 420},
    {"name": "Truffle Mushroom Pasta", "cost_inr": 115, "price_inr": 340, "sold": 160},
    {"name": "Classic Veg Biryani", "cost_inr": 110, "price_inr": 220, "sold": 510},
    {"name": "Artisan Cold Brew", "cost_inr": 45, "price_inr": 210, "sold": 390},
    {"name": "Avocado Toast Deluxe", "cost_inr": 155, "price_inr": 260, "sold": 90},
    {"name": "Berry Cheesecake Jar", "cost_inr": 80, "price_inr": 240, "sold": 140},
]

def predict_shelf_life(item: str, storage_temp_c: float, hours_elapsed: float, humidity_pct: float = 75.0) -> dict[str, Any]:
    prof = ITEMS.get(item, ITEMS["Fresh Milk"])
    delta_t = float(storage_temp_c) - prof["ref_temp_c"]
    accel = prof["q10"] ** (delta_t / 10.0)
    hum_factor = 1.0 + max(0.0, (float(humidity_pct) - 80.0) * 0.015)
    eff_life_days = prof["base_life_days"] / max(accel * hum_factor, 0.2)
    eff_life_h = eff_life_days * 24.0
    remaining_h = max(0.0, eff_life_h - float(hours_elapsed))
    freshness = max(0.0, min(100.0, (remaining_h / max(eff_life_h, 1.0)) * 100.0))
    status = "FRESH" if freshness >= 60 else "USE_SOON_FIFO" if freshness >= 25 else "SPOILAGE_RISK"
    return {
        "item": item, "ref_temp_c": prof["ref_temp_c"], "storage_temp_c": storage_temp_c,
        "effective_life_hours": round(eff_life_h, 1), "remaining_hours": round(remaining_h, 1),
        "remaining_days": round(remaining_h / 24.0, 2), "freshness_pct": round(freshness, 1), "status": status,
        "acceleration_factor": round(accel, 2),
    }

def menu_engineering(dishes: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    src = dishes or MENU_SEEDS
    enriched = [{**d, "margin_inr": d["price_inr"] - d["cost_inr"], "food_cost_pct": round(d["cost_inr"] / max(d["price_inr"], 1) * 100, 1), "profit_inr": (d["price_inr"] - d["cost_inr"]) * d["sold"]} for d in src]
    avg_m = sum(x["margin_inr"] for x in enriched) / max(len(enriched), 1)
    avg_s = sum(x["sold"] for x in enriched) / max(len(enriched), 1)
    for x in enriched:
        hi_m = x["margin_inr"] >= avg_m; hi_s = x["sold"] >= avg_s
        x["quadrant"] = "STAR" if hi_m and hi_s else "PUZZLE" if hi_m else "PLOWHORSE" if hi_s else "DOG"
    return {"avg_margin_inr": round(avg_m, 1), "avg_sold": round(avg_s, 1), "dishes": enriched}
