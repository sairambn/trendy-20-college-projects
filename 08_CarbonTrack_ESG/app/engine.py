"""CarbonTrack ESG — GHG Protocol Scope 1, 2 & 3 Accounting & Net-Zero Engine."""
from __future__ import annotations

from typing import Any

# kg CO2e per unit (DEFRA / EPA / CEA India-aligned reference factors)
EMISSION_FACTORS: dict[str, dict[str, Any]] = {
    "diesel_liters": {"scope": 1, "label": "Diesel Fleet Fuel", "unit": "liters", "kg_per_unit": 2.68},
    "natural_gas_m3": {"scope": 1, "label": "Natural Gas Heating", "unit": "m³", "kg_per_unit": 2.02},
    "refrigerant_kg": {"scope": 1, "label": "HVAC Refrigerant Leak (R410A)", "unit": "kg", "kg_per_unit": 2088.0},
    "electricity_kwh": {"scope": 2, "label": "Grid Electricity", "unit": "kWh", "kg_per_unit": 0.82},
    "district_cooling_kwh": {"scope": 2, "label": "District Cooling", "unit": "kWh", "kg_per_unit": 0.19},
    "flight_short_km": {"scope": 3, "label": "Short-Haul Business Flight", "unit": "p-km", "kg_per_unit": 0.255},
    "flight_long_km": {"scope": 3, "label": "Long-Haul Business Flight", "unit": "p-km", "kg_per_unit": 0.195},
    "commute_car_km": {"scope": 3, "label": "Employee Car Commute", "unit": "km", "kg_per_unit": 0.171},
    "cloud_compute_kwh": {"scope": 3, "label": "Cloud Data Center Usage", "unit": "kWh", "kg_per_unit": 0.45},
    "freight_ton_km": {"scope": 3, "label": "Road Freight Logistics", "unit": "t-km", "kg_per_unit": 0.105},
    "waste_landfill_kg": {"scope": 3, "label": "Landfill Solid Waste", "unit": "kg", "kg_per_unit": 0.58},
    "purchased_paper_kg": {"scope": 3, "label": "Paper & Packaging", "unit": "kg", "kg_per_unit": 1.32},
}

ABATEMENT_LEVERS = [
    {"id": "solar_ppa", "title": "Switch 60% Electricity to Solar PPA", "scope": 2, "reduction_pct": 60, "cost_per_ton_inr": 1200},
    {"id": "ev_fleet", "title": "Electrify 50% Diesel Fleet", "scope": 1, "reduction_pct": 45, "cost_per_ton_inr": 2800},
    {"id": "remote_work", "title": "Hybrid Work (Cut Commute 35%)", "scope": 3, "reduction_pct": 12, "cost_per_ton_inr": 250},
    {"id": "green_cloud", "title": "Migrate to Low-Carbon Cloud Regions", "scope": 3, "reduction_pct": 8, "cost_per_ton_inr": 600},
    {"id": "waste_divert", "title": "Zero-Landfill Compost & Recycle", "scope": 3, "reduction_pct": 5, "cost_per_ton_inr": 900},
]


def calc_entry_tco2e(activity_key: str, quantity: float) -> dict[str, Any]:
    if activity_key not in EMISSION_FACTORS:
        raise ValueError(f"Unknown activity_key: {activity_key}")
    f = EMISSION_FACTORS[activity_key]
    qty = max(0.0, float(quantity))
    tco2e = round((qty * f["kg_per_unit"]) / 1000.0, 4)
    return {"activity_key": activity_key, "label": f["label"], "scope": f["scope"], "unit": f["unit"], "quantity": qty, "kg_per_unit": f["kg_per_unit"], "tco2e": tco2e}


def summarize_inventory(entries: list[dict[str, Any]], employees: int = 120, revenue_cr: float = 25.0) -> dict[str, Any]:
    s1 = round(sum(e["tco2e"] for e in entries if int(e["scope"]) == 1), 3)
    s2 = round(sum(e["tco2e"] for e in entries if int(e["scope"]) == 2), 3)
    s3 = round(sum(e["tco2e"] for e in entries if int(e["scope"]) == 3), 3)
    total = round(s1 + s2 + s3, 3)
    intensity_emp = round(total / max(employees, 1), 2)
    intensity_rev = round(total / max(revenue_cr, 0.1), 2)
    # ESG disclosure & intensity grade (0-100)
    score = max(15, min(98, round(100 - intensity_emp * 6.5 + (12 if s3 > 0 else 0))))
    grade = "A+" if score >= 85 else "A" if score >= 75 else "B" if score >= 60 else "C" if score >= 45 else "D"
    return {
        "scope1_tco2e": s1, "scope2_tco2e": s2, "scope3_tco2e": s3, "total_tco2e": total,
        "intensity_per_employee": intensity_emp, "intensity_per_cr_inr": intensity_rev,
        "esg_score": score, "esg_grade": grade, "entry_count": len(entries),
        "trees_equivalent": round(total * 46),
    }


def plan_net_zero(summary: dict[str, Any], selected_levers: list[str] | None = None, target_year: int = 2040) -> dict[str, Any]:
    s_map = {1: summary["scope1_tco2e"], 2: summary["scope2_tco2e"], 3: summary["scope3_tco2e"]}
    total = max(summary["total_tco2e"], 0.001)
    active = set(selected_levers or [l["id"] for l in ABATEMENT_LEVERS[:3]])
    reductions = []
    abated_total = 0.0
    total_cost_inr = 0.0
    for lv in ABATEMENT_LEVERS:
        if lv["id"] not in active:
            continue
        t_cut = round(s_map[lv["scope"]] * (lv["reduction_pct"] / 100.0), 3)
        cost = round(t_cut * lv["cost_per_ton_inr"], 0)
        abated_total += t_cut
        total_cost_inr += cost
        reductions.append({**lv, "abated_tco2e": t_cut, "est_cost_inr": cost})
    residual = round(max(0.0, total - abated_total), 3)
    years = max(1, target_year - 2026)
    pathway = [{"year": 2026 + y, "baseline": round(total, 1), "projected": round(total - (abated_total * (y / years)), 1)} for y in range(years + 1)]
    return {"abated_tco2e": round(abated_total, 3), "reduction_pct": round(min(100.0, abated_total / total * 100.0), 1), "residual_tco2e": residual, "total_cost_inr": total_cost_inr, "reductions": reductions, "pathway": pathway}
