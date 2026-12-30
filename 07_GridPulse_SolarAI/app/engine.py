"""GridPulse SolarAI — Solar Array Sizing, Battery Arbitrage & 25-Year NPV/IRR Engine."""
from __future__ import annotations

import math
from typing import Any

CITY_IRRADIANCE = {
    "Chennai": {"psh": 5.5, "temp_c": 30.0},
    "Bengaluru": {"psh": 5.1, "temp_c": 24.5},
    "Hyderabad": {"psh": 5.4, "temp_c": 27.5},
    "Pune": {"psh": 5.3, "temp_c": 25.0},
    "Jaipur": {"psh": 5.9, "temp_c": 28.0},
    "Mumbai": {"psh": 4.9, "temp_c": 28.5},
    "Delhi": {"psh": 5.2, "temp_c": 27.0},
    "Coimbatore": {"psh": 5.6, "temp_c": 26.5},
}

SOLAR_SHAPE_24H = [0, 0, 0, 0, 0, 0.03, 0.14, 0.34, 0.58, 0.78, 0.92, 1.0, 0.98, 0.90, 0.74, 0.52, 0.28, 0.10, 0.02, 0, 0, 0, 0, 0]
LOAD_SHAPE_24H = [0.42, 0.38, 0.36, 0.35, 0.38, 0.48, 0.65, 0.78, 0.72, 0.64, 0.62, 0.68, 0.74, 0.72, 0.68, 0.70, 0.80, 0.94, 1.00, 0.96, 0.86, 0.72, 0.58, 0.48]


def _compute_irr(cashflows: list[float]) -> float:
    lo, hi = -0.2, 1.5
    for _ in range(60):
        mid = (lo + hi) / 2.0
        npv = sum(cf / ((1.0 + mid) ** t) for t, cf in enumerate(cashflows))
        if npv > 0:
            lo = mid
        else:
            hi = mid
    return round(((lo + hi) / 2.0) * 100.0, 2)


def simulate_microgrid(params: dict[str, Any]) -> dict[str, Any]:
    city = str(params.get("city", "Chennai"))
    profile = CITY_IRRADIANCE.get(city, CITY_IRRADIANCE["Chennai"])
    psh = float(params.get("psh", profile["psh"]))
    monthly_kwh = max(100.0, float(params.get("monthly_kwh", 900.0)))
    tariff_inr = max(1.0, float(params.get("tariff_inr", 8.5)))
    export_rate = float(params.get("export_rate_inr", 3.5))
    battery_kwh = max(0.0, float(params.get("battery_kwh", 10.0)))
    cost_per_kw = max(25000.0, float(params.get("cost_per_kw_inr", 55000.0)))
    battery_cost_per_kwh = float(params.get("battery_cost_per_kwh_inr", 18000.0))
    subsidy_pct = max(0.0, min(60.0, float(params.get("subsidy_pct", 20.0))))
    discount_rate = float(params.get("discount_rate", 0.08))

    pr = 0.78  # Performance ratio (inverter + temp + wiring losses)
    daily_load = monthly_kwh / 30.0
    recommended_kw = round(max(1.0, daily_load / max(psh * pr, 1.0)), 2)
    array_kw = round(float(params.get("array_kw") or recommended_kw), 2)

    # 24-hour dispatch & battery SoC arbitrage
    solar_scale = (array_kw * psh * pr) / sum(SOLAR_SHAPE_24H)
    load_scale = daily_load / sum(LOAD_SHAPE_24H)
    soc = battery_kwh * 0.2
    soc_min, soc_max = battery_kwh * 0.1, battery_kwh * 0.95
    eta = 0.92
    hourly = []
    grid_import_sum = 0.0
    grid_export_sum = 0.0
    solar_total = 0.0
    self_consumed = 0.0
    peak_before = 0.0
    peak_after = 0.0

    for h in range(24):
        gen = solar_scale * SOLAR_SHAPE_24H[h]
        load = load_scale * LOAD_SHAPE_24H[h]
        peak_before = max(peak_before, load)
        direct = min(gen, load)
        surplus = gen - direct
        deficit = load - direct
        chg = 0.0
        dis = 0.0
        if surplus > 0 and battery_kwh > 0:
            headroom = max(0.0, soc_max - soc)
            chg = min(surplus, headroom / eta)
            soc += chg * eta
            surplus -= chg
        if deficit > 0 and battery_kwh > 0:
            avail = max(0.0, soc - soc_min)
            dis = min(deficit, avail * eta)
            soc -= dis / eta
            deficit -= dis
        grid_import_sum += deficit
        grid_export_sum += surplus
        solar_total += gen
        self_consumed += direct + dis
        peak_after = max(peak_after, deficit)
        hourly.append({
            "hour": h,
            "solar_kw": round(gen, 2),
            "load_kw": round(load, 2),
            "grid_import_kw": round(deficit, 2),
            "grid_export_kw": round(surplus, 2),
            "battery_soc_pct": round((soc / battery_kwh) * 100.0, 1) if battery_kwh > 0 else 0.0,
        })

    gross_capex = array_kw * cost_per_kw + battery_kwh * battery_cost_per_kwh
    net_capex = gross_capex * (1.0 - subsidy_pct / 100.0)
    year1_gen_kwh = solar_total * 365.0
    annual_bill_before = monthly_kwh * 12.0 * tariff_inr
    annual_import_cost = grid_import_sum * 365.0 * tariff_inr
    annual_export_rev = grid_export_sum * 365.0 * export_rate
    year1_savings = max(0.0, annual_bill_before - annual_import_cost + annual_export_rev)

    cashflows = [-net_capex]
    cumulative = -net_capex
    payback_year = None
    yearly = []
    degrad = 0.005
    tariff_esc = 0.04
    for yr in range(1, 26):
        gen_yr = year1_gen_kwh * ((1.0 - degrad) ** (yr - 1))
        sav_yr = year1_savings * ((1.0 - degrad) ** (yr - 1)) * ((1.0 + tariff_esc) ** (yr - 1))
        om_yr = net_capex * 0.01
        net_cf = sav_yr - om_yr
        cashflows.append(net_cf)
        prev_cum = cumulative
        cumulative += net_cf
        if payback_year is None and cumulative >= 0:
            payback_year = round((yr - 1) + abs(prev_cum) / max(net_cf, 1.0), 2)
        yearly.append({"year": yr, "generation_kwh": round(gen_yr, 1), "net_cashflow": round(net_cf, 0), "cumulative_inr": round(cumulative, 0)})

    npv = sum(cf / ((1.0 + discount_rate) ** t) for t, cf in enumerate(cashflows))
    irr = _compute_irr(cashflows)
    co2_saved_tons_25y = round(sum(y["generation_kwh"] for y in yearly) * 0.82 / 1000.0, 2)

    return {
        "city": city,
        "recommended_kw": recommended_kw,
        "array_kw": array_kw,
        "battery_kwh": battery_kwh,
        "roof_area_sqft": round(array_kw * 95.0, 0),
        "gross_capex_inr": round(gross_capex, 0),
        "net_capex_inr": round(net_capex, 0),
        "year1_generation_kwh": round(year1_gen_kwh, 1),
        "year1_savings_inr": round(year1_savings, 0),
        "self_consumption_pct": round((self_consumed / max(solar_total, 0.01)) * 100.0, 1),
        "peak_shaving_pct": round(((peak_before - peak_after) / max(peak_before, 0.01)) * 100.0, 1),
        "payback_years": payback_year or 25.0,
        "npv_inr": round(npv, 0),
        "irr_pct": irr,
        "co2_saved_tons_25y": co2_saved_tons_25y,
        "hourly": hourly,
        "yearly": yearly,
    }
