"""DisasterAlert Net — Multi-Hazard Risk Scoring & Dijkstra Safe Evacuation Router."""
from __future__ import annotations
import heapq
from typing import Any

# Nodes & weighted road segments for evacuation graph
NODES = {
    "Z1": (60, 70, "Coastal Ward A"), "Z2": (210, 60, "River Bank B"), "Z3": (370, 70, "Market Square"),
    "Z4": (520, 65, "North Hospital"), "Z5": (110, 195, "Old Bridge"), "Z6": (280, 185, "Central Junction"),
    "Z7": (450, 195, "East Flyover"), "Z8": (160, 315, "South Depot"), "Z9": (340, 315, "Civic Shelter"),
    "Z10": (520, 310, "Hilltop Relief Base"),
}
EDGES = [
    ("Z1","Z2",3.2,"flood"), ("Z2","Z3",2.8,"flood"), ("Z3","Z4",3.0,"clear"),
    ("Z1","Z5",2.5,"cyclone"), ("Z2","Z5",2.2,"flood"), ("Z2","Z6",2.9,"flood"),
    ("Z3","Z6",2.4,"clear"), ("Z3","Z7",2.6,"clear"), ("Z4","Z7",2.5,"clear"),
    ("Z5","Z6",2.7,"quake"), ("Z5","Z8",2.8,"cyclone"), ("Z6","Z7",2.3,"clear"),
    ("Z6","Z9",2.6,"clear"), ("Z7","Z10",2.9,"clear"), ("Z8","Z9",2.4,"quake"), ("Z9","Z10",2.2,"clear"),
]

def hazard_risk_score(rainfall_mm: float, river_pct: float, wind_kmh: float, seismic_mag: float) -> dict[str, Any]:
    flood = min(100, rainfall_mm * 0.42 + river_pct * 0.58)
    cyclone = min(100, max(0, (wind_kmh - 30) * 0.95))
    quake = min(100, max(0, (seismic_mag - 2.0) * 18.0))
    composite = round(0.45 * flood + 0.30 * cyclone + 0.25 * quake, 1)
    level = "RED_EVACUATE" if composite >= 65 else "ORANGE_ALERT" if composite >= 42 else "YELLOW_WATCH" if composite >= 22 else "GREEN_NORMAL"
    return {"composite_risk": composite, "level": level, "flood": round(flood,1), "cyclone": round(cyclone,1), "quake": round(quake,1)}

def dijkstra_safe_route(start: str, goal: str, blocked_hazard: str = "flood") -> dict[str, Any]:
    adj: dict[str, list[tuple[str, float, str]]] = {k: [] for k in NODES}
    for u, v, d, hz in EDGES:
        penalty = 8.0 if hz == blocked_hazard else 0.0
        w = round(d + penalty, 2)
        adj[u].append((v, w, hz)); adj[v].append((u, w, hz))
    pq = [(0.0, start, [start])]
    seen: dict[str, float] = {}
    while pq:
        cost, cur, path = heapq.heappop(pq)
        if cur == goal:
            return {"start": start, "goal": goal, "path": path, "risk_cost": round(cost, 2), "avoided_hazard": blocked_hazard, "nodes": NODES, "edges": EDGES}
        if cur in seen and seen[cur] <= cost: continue
        seen[cur] = cost
        for nxt, w, _ in adj.get(cur, []):
            heapq.heappush(pq, (cost + w, nxt, path + [nxt]))
    return {"start": start, "goal": goal, "path": [], "risk_cost": 999.0, "avoided_hazard": blocked_hazard, "nodes": NODES, "edges": EDGES}
