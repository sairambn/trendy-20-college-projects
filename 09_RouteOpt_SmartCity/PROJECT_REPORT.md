# RouteOpt SmartCity — Project Report & Viva Handbook
## 1. Abstract
Smart-city municipal waste collection and last-mile delivery lose 20–40% fuel on suboptimal routes. RouteOpt SmartCity applies Nearest-Neighbor initialization followed by 2-opt local search to eliminate crossing tours, quantifying exact km, diesel, INR, and CO₂ savings on an interactive SVG city grid.
## 2. Algorithms
- **Nearest Neighbor**: Greedy $O(n^2)$ tour construction from Depot.
- **2-opt Swap**: For edges $(i-1,i)$ and $(j,j+1)$, reverse segment $[i..j]$ whenever $d(i-1,j)+d(i,j+1) < d(i-1,i)+d(j,j+1)$.
- **Savings**: Fuel saved = $\Delta d / \text{kmpl}$, CO₂ saved = $\text{Fuel}_L \times 2.68\text{ kg/L}$.
## 3. References (IEEE)
1. G. A. Croes, "A method for solving traveling-salesman problems," *Operations Research*, 1958.
2. D. S. Johnson, "Local optimization and the traveling salesman problem," *ICALP*, 1990.
## 4. 15 Viva Q&As
1. **Why is TSP NP-hard?** Exact brute force requires $(n-1)!/2$ tours.
2. **Why combine NN + 2-opt?** NN gives a fast valid tour; 2-opt removes crossing inefficiencies.
3. **What is the geometry of a 2-opt swap?** Replaces two crossing edges with two non-crossing edges (triangle inequality guarantees shorter length).
4. **Is 2-opt guaranteed globally optimal?** No — it finds a strong local optimum rapidly.
5. **What is depot node?** Starting and ending warehouse/dump station (`stop_type='depot'`).
6. **Time complexity of one 2-opt pass?** $O(n^2)$.
7. **How is fuel CO₂ factor derived?** Standard diesel combustion emits ~2.68 kg CO₂ per liter.
8. **How are Euclidean distances scaled?** `scale_km = 0.25 km` per grid unit.
9. **What is a manifest?** Ordered list of stops assigned to the vehicle.
10. **What prevents deleting the depot?** SQL guard `AND stop_type != 'depot'`.
11. **What is Vehicle Routing Problem (VRP)?** Multi-vehicle extension of TSP with capacity constraints.
12. **How can students extend it?** Add Haversine GPS coordinates, time windows, or multi-truck Clarke-Wright savings.
13. **What makes the UI interactive?** Clicking anywhere on the SVG populates `(x,y)` coordinates for new stops.
14. **How do you compare naive vs optimized?** One-click toggle overlays dashed red naive tour vs solid yellow 2-opt tour.
15. **Testing result?** `tests/test_app.py` proves 2-opt saves >10% over naive order (OK).
