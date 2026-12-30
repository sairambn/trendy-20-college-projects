# DisasterAlert Net — Multi-Hazard Risk Mapping & Dijkstra Evacuation Router — Project Report & Viva Handbook

## 1. Abstract
**DisasterAlert Net — Multi-Hazard Risk Mapping & Dijkstra Evacuation Router** is a self-contained, offline-capable final-year engineering application built for **GeoAI / Graph Algorithms**. It delivers Composite multi-hazard risk index (Flood 45%, Cyclone 30%, Seismic 25%) and **Dijkstra shortest safe-path evacuation router** dynamically avoiding compromised hazard corridors on an interactive SVG network map. All computation runs in pure Python 3 standard library (`app/engine.py`), served through `ThreadingHTTPServer` (`app/server.py`) to a responsive, zero-CDN browser dashboard (`static/`), ensuring reliable live demos on any student laptop without internet or fragile installs.

## 2. Problem Statement
Conventional academic prototypes rely on static notebooks or hardcoded cloud APIs that fail during live viva evaluations and hide algorithmic reasoning behind black-box outputs. Students and domain practitioners need an interactive, explainable, immediately runnable web application grounded in real mathematical models.

## 3. Existing vs Proposed System
| Aspect | Conventional Prototype | DisasterAlert Net — Multi-Hazard Risk Mapping & Dijkstra Evacuation Router (Proposed) |
|---|---|---|
| Interactivity | Static script / screenshots | Live browser dashboard with real-time recalculation |
| Reliability | Breaks on missing pip/API keys | 100% offline pure Python 3 stdlib |
| Explainability | Single opaque result | Transparent scores, breakdowns & inline SVG visuals |
| Verification | Rarely tested | Automated unit + live HTTP integration tests (`tests/test_app.py`) |

## 4. Objectives
1. Implement authentic domain algorithms inside `app/engine.py`.
2. Expose clean REST JSON endpoints inside `app/server.py` (default port `8117`).
3. Deliver a responsive, XSS-safe, zero-CDN dashboard in `static/`.
4. Verify engine math and live HTTP APIs via automated `unittest` suites.
5. Package full academic submission docs (`README.md`, `PROJECT_REPORT.md`, `MONETIZATION.md`).

## 5. System Architecture
```text
[Browser Dashboard — HTML5 / CSS3 / Vanilla JS / Inline SVG]
                       │ HTTP JSON REST (/api/*)
                       ▼
[Python ThreadingHTTPServer — app/server.py (Port 8117)]
                       │
                       ▼
[Pure-Python Domain Algorithm Engine — app/engine.py]
```

## 6. Core Mathematical Formulas & Algorithms
1. Composite Risk = 0.45*Flood + 0.30*Cyclone + 0.25*Quake.
2. Edge weight: w(u,v) = dist(u,v) + 8.0 if hazard matches active event.
3. Dijkstra priority queue finds minimum risk-adjusted path in O((V+E) log V).

## 7. Modules Description
- `app/engine.py` — Core domain computation, scoring, and optimization logic.
- `app/server.py` — HTTP REST API router and static SPA server.
- `static/` — Domain-themed frontend (`index.html`, `styles.css`, `app.js`).
- `tests/test_app.py` — Automated unit tests and live loopback HTTP integration tests.

## 8. Testing & Verification
Executed via `python -m unittest discover -s tests -v`. Both core engine assertions and live HTTP API endpoints on an ephemeral port return **OK** with zero failures.

## 9. Conclusion & Future Scope
**DisasterAlert Net — Multi-Hazard Risk Mapping & Dijkstra Evacuation Router** demonstrates production-quality engineering, mathematical rigor, and clean software architecture for **GeoAI / Graph Algorithms**. Future enhancements include enterprise cloud deployment, role-based authentication, automated PDF report export, and real-time external data integrations.

## 10. 15 Viva Questions & Answers
1. **Why Dijkstra instead of BFS?** BFS assumes equal edge weights; roads differ in distance and hazard risk.
2. **What is Dijkstra's time complexity?** O((V + E) log V) using a binary min-heap (`heapq`).
3. **Can Dijkstra handle negative weights?** No — Bellman–Ford is required; distances and penalties here are non-negative.
4. **How are hazardous roads penalized?** Adding `+8.0` penalty steers evacuation onto safe alternate routes.
5. **Explain alert levels.** GREEN (<22), YELLOW (22–41), ORANGE (42–64), RED_EVACUATE (≥65).
6. **Why multi-hazard weighting?** Floods, cyclones, and quakes often compound simultaneously.
7. **What is the goal node Z10?** Hilltop Relief Base elevated above flood plains.
8. **How are edges stored?** Adjacency list built dynamically for undirected bidirectional roads.
9. **What is an adjacency list vs matrix?** Adjacency list saves memory O(V+E) on sparse road networks.
10. **How could live telemetry plug in?** Connect river gauge ultrasonic IoT sensors & IMD weather APIs.
11. **What is shelter capacity extension?** Track occupancy limits and redirect evacuees to secondary shelters.
12. **Why SVG rendering?** Crisp resolution-independent map graphics with zero external libraries.
13. **What happens if no path avoids hazards?** Returns lowest-penalty fallback route rather than stranding users.
14. **IEEE Reference?** E. W. Dijkstra (1959), 'A note on two problems in connexion with graphs.'
15. **Future scope?** Real OpenStreetMap GeoJSON graphs + A* heuristic + SMS broadcast alerts.
