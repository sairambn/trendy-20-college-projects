# RouteOpt SmartCity — Project Report & Viva Handbook

## 1. Abstract
Urban waste collection and parcel delivery fleets waste 15–35% of fuel driving unoptimized, crossing paths. **RouteOpt SmartCity** models stops as nodes on a city coordinate grid and solves the Traveling Salesperson Problem (TSP) via **Nearest-Neighbor construction** followed by **2-opt edge-crossing elimination**, reporting exact distance, diesel, INR, and CO₂ savings in real time.

## 2. Problem Statement
Exact TSP brute force scales at $O((n-1)!/2)$, becoming intractable beyond ~12 stops. Cities and SMEs need fast heuristic solvers coupled with visual dispatch verification.

## 3. Core Algorithms & Formulas
1. **Euclidean Grid Metric**: $d(a,b) = 0.25\sqrt{(x_a-x_b)^2 + (y_a-y_b)^2}$ km.
2. **Nearest-Neighbor Tour**: Greedy $O(n^2)$ selection of closest unvisited stop from Depot.
3. **2-opt Local Search**: Iteratively reverses sub-segment $[i..j]$ whenever $d(i-1,j)+d(i,j+1) < d(i-1,i)+d(j,j+1)$, removing crossing edges.
4. **Savings Model**: Fuel saved = $\Delta d / 6.5\text{ km/L}$, CO₂ saved = $\text{Fuel}_L \times 2.68\text{ kg/L}$.

## 4. Database Schema & API
SQLite `stops` table (`id`, `name`, `x`, `y`, `demand_kg`, `stop_type`) protected against deleting the depot. REST API: `GET /api/optimize`, `/api/stops`; `POST /api/stops`; `DELETE /api/stops/<id>`.

## 5. Testing & Verification
`python -m unittest discover -s tests` (**OK**): verifies 2-opt beats naive order by >10% and HTTP `/api/optimize` returns a full manifest.

## 6. References (IEEE)
1. G. A. Croes, "A method for solving traveling-salesman problems," *Operations Research*, vol. 6, no. 6, 1958.
2. D. S. Johnson, "Local optimization and the traveling salesman problem," *Proc. ICALP*, 1990.

## 7. 15 Viva Questions & Answers
1. **Why is TSP NP-hard?** No known polynomial-time algorithm guarantees exact global optimum for arbitrary graphs.
2. **What is a heuristic vs exact solver?** Heuristics trade guaranteed optimality for millisecond execution on practical inputs.
3. **Why combine NN with 2-opt?** NN constructs a fast initial tour; 2-opt polishes out inefficient crossings.
4. **Explain triangle inequality in 2-opt.** Uncrossing two intersecting edges on a Euclidean plane strictly reduces total perimeter.
5. **Time complexity of one 2-opt pass?** $O(n^2)$.
6. **Is 2-opt guaranteed globally optimal?** No, it reaches a 2-opt local minimum.
7. **What is the Depot node?** Starting and ending base location (`stop_type='depot'`).
8. **How is depot deletion prevented?** SQL `WHERE id=? AND stop_type != 'depot'`.
9. **What is Vehicle Routing Problem (VRP)?** Multi-vehicle capacity-constrained generalization of TSP.
10. **How is diesel CO₂ calculated?** Standard factor of `2.68 kg CO₂ per liter` of diesel burned.
11. **What are 2-opt swaps?** Count of segment reversals that reduced tour length.
12. **How does click-to-add work?** SVG bounding-box click converts pixel offset to `(x,y)` coordinates.
13. **What is estimated route time?** Travel time at 28 km/h average city speed + 4.5 min dwell per stop.
14. **How could real GPS replace the grid?** Use Haversine distance or OSRM road-network matrix.
15. **Future scope?** Multi-truck Clarke–Wright savings, live traffic weights, and time-window constraints (VRPTW).
