"""RouteOpt SmartCity — Nearest-Neighbor + 2-opt TSP Solver & Fleet Emissions Engine."""
from __future__ import annotations

import math
from typing import Any


def euclid_km(a: dict[str, Any], b: dict[str, Any], scale_km: float = 0.25) -> float:
    return math.hypot(float(a["x"]) - float(b["x"]), float(a["y"]) - float(b["y"])) * scale_km


def route_distance(order: list[int], nodes: list[dict[str, Any]]) -> float:
    if len(order) < 2:
        return 0.0
    total = 0.0
    for i in range(len(order) - 1):
        total += euclid_km(nodes[order[i]], nodes[order[i + 1]])
    return total


def solve_nearest_neighbor(nodes: list[dict[str, Any]]) -> list[int]:
    if len(nodes) <= 2:
        return list(range(len(nodes))) + ([0] if len(nodes) > 1 else [])
    unvisited = set(range(1, len(nodes)))
    tour = [0]
    while unvisited:
        cur = tour[-1]
        nxt = min(unvisited, key=lambda j: euclid_km(nodes[cur], nodes[j]))
        tour.append(nxt)
        unvisited.remove(nxt)
    tour.append(0)
    return tour


def solve_two_opt(nodes: list[dict[str, Any]], initial: list[int] | None = None, max_iters: int = 80) -> tuple[list[int], int]:
    """2-opt local search eliminating crossing edges until local optimum."""
    tour = list(initial or solve_nearest_neighbor(nodes))
    n = len(tour)
    swaps = 0
    if n <= 4:
        return tour, swaps
    improved = True
    iters = 0
    while improved and iters < max_iters:
        improved = False
        iters += 1
        for i in range(1, n - 2):
            for j in range(i + 1, n - 1):
                d_old = euclid_km(nodes[tour[i - 1]], nodes[tour[i]]) + euclid_km(nodes[tour[j]], nodes[tour[j + 1]])
                d_new = euclid_km(nodes[tour[i - 1]], nodes[tour[j]]) + euclid_km(nodes[tour[i]], nodes[tour[j + 1]])
                if d_new + 1e-6 < d_old:
                    tour[i : j + 1] = reversed(tour[i : j + 1])
                    swaps += 1
                    improved = True
    return tour, swaps


def optimize_dispatch(stops: list[dict[str, Any]], fuel_km_per_l: float = 6.5, diesel_price_inr: float = 94.0) -> dict[str, Any]:
    if not stops:
        return {"naive_km": 0, "nn_km": 0, "opt_km": 0, "savings_pct": 0, "fuel_saved_l": 0, "cost_saved_inr": 0, "co2_saved_kg": 0, "swaps": 0, "naive_order": [], "opt_order": [], "nodes": []}
    naive_order = list(range(len(stops))) + ([0] if len(stops) > 1 else [])
    nn_order = solve_nearest_neighbor(stops)
    opt_order, swaps = solve_two_opt(stops, nn_order)

    naive_km = round(route_distance(naive_order, stops), 2)
    nn_km = round(route_distance(nn_order, stops), 2)
    opt_km = round(route_distance(opt_order, stops), 2)
    saved_km = max(0.0, naive_km - opt_km)
    savings_pct = round((saved_km / max(naive_km, 0.01)) * 100.0, 1)
    fuel_saved_l = round(saved_km / max(fuel_km_per_l, 0.5), 2)
    cost_saved_inr = round(fuel_saved_l * diesel_price_inr, 0)
    co2_saved_kg = round(fuel_saved_l * 2.68, 2)
    total_load_kg = sum(float(s.get("demand_kg", 0)) for s in stops)
    est_time_min = round((opt_km / 28.0) * 60.0 + (len(stops) - 1) * 4.5, 1)

    return {
        "nodes": stops,
        "naive_order": naive_order,
        "nn_order": nn_order,
        "opt_order": opt_order,
        "naive_km": naive_km,
        "nn_km": nn_km,
        "opt_km": opt_km,
        "saved_km": round(saved_km, 2),
        "savings_pct": savings_pct,
        "fuel_saved_l": fuel_saved_l,
        "cost_saved_inr": cost_saved_inr,
        "co2_saved_kg": co2_saved_kg,
        "swaps": swaps,
        "total_load_kg": round(total_load_kg, 1),
        "est_time_min": est_time_min,
        "manifest": [stops[i] for i in opt_order],
    }
