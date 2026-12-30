"""TrafficFlow Signal — Webster's Optimal Adaptive Signal Timing & Queue Delay Engine."""
from __future__ import annotations

from typing import Any


def compute_webster_timing(
    flows_vph: dict[str, float],
    saturation_vph: float = 1800.0,
    lost_time_per_phase_s: float = 4.0,
    emergency_lane: str | None = None,
) -> dict[str, Any]:
    """
    Computes Webster's (1958) optimal cycle length C0 = (1.5*L + 5) / (1 - Y)
    and proportional green splits for 4-way smart intersection (N, S, E, W).
    """
    lanes = ["N", "S", "E", "W"]
    f = {k: max(40.0, float(flows_vph.get(k, 300.0))) for k in lanes}
    # Pair into 2 critical phases: NS and EW
    y_ns = max(f["N"], f["S"]) / max(saturation_vph, 800.0)
    y_ew = max(f["E"], f["W"]) / max(saturation_vph, 800.0)
    y_sum = min(0.88, y_ns + y_ew)
    lost_total = lost_time_per_phase_s * 2.0

    c_opt = round(max(40.0, min(140.0, (1.5 * lost_total + 5.0) / max(1.0 - y_sum, 0.12))), 1)
    effective_green = max(20.0, c_opt - lost_total)
    g_ns = round(max(12.0, effective_green * (y_ns / max(y_ns + y_ew, 0.01))), 1)
    g_ew = round(max(12.0, effective_green - g_ns), 1)

    if emergency_lane in ("N", "S"):
        g_ns, g_ew, c_opt = 50.0, 10.0, 68.0
    elif emergency_lane in ("E", "W"):
        g_ns, g_ew, c_opt = 10.0, 50.0, 68.0

    def avg_delay_sec(cycle: float, green: float, flow: float) -> float:
        lam = max(0.05, min(0.95, green / max(cycle, 1.0)))
        q = flow / 3600.0
        cap = (saturation_vph / 3600.0) * lam
        x = min(0.97, q / max(cap, 0.01))
        d1 = (cycle * ((1.0 - lam) ** 2)) / (2.0 * max(1.0 - lam * x, 0.05))
        d2 = (x ** 2) / (2.0 * max(q, 0.01) * max(1.0 - x, 0.03))
        return round(min(180.0, d1 + min(d2, 60.0)), 1)

    fixed_cycle, fixed_g = 90.0, 41.0
    lane_stats = []
    for k in lanes:
        g_k = g_ns if k in ("N", "S") else g_ew
        d_adapt = avg_delay_sec(c_opt, g_k, f[k])
        d_fixed = avg_delay_sec(fixed_cycle, fixed_g, f[k])
        lane_stats.append({
            "lane": k,
            "flow_vph": round(f[k]),
            "fixed_green_s": fixed_g,
            "adaptive_green_s": g_k,
            "fixed_delay_s": d_fixed,
            "adaptive_delay_s": d_adapt,
            "queue_veh": round((f[k] / 3600.0) * (c_opt - g_k), 1),
        })

    avg_fixed = round(sum(s["fixed_delay_s"] * s["flow_vph"] for s in lane_stats) / sum(s["flow_vph"] for s in lane_stats), 1)
    avg_adapt = round(sum(s["adaptive_delay_s"] * s["flow_vph"] for s in lane_stats) / sum(s["flow_vph"] for s in lane_stats), 1)
    delay_reduction_pct = round(max(0.0, (avg_fixed - avg_adapt) / max(avg_fixed, 0.1) * 100.0), 1)
    return {
        "cycle_s": c_opt,
        "ns_green_s": g_ns,
        "ew_green_s": g_ew,
        "saturation_ratio_y": round(y_sum, 3),
        "emergency_preemption": emergency_lane or "NONE",
        "avg_fixed_delay_s": avg_fixed,
        "avg_adaptive_delay_s": avg_adapt,
        "delay_reduction_pct": delay_reduction_pct,
        "lane_stats": lane_stats,
    }
