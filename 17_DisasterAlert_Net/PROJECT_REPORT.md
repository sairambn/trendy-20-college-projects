# DisasterAlert Net — Project Report & Viva Handbook
## 1. Abstract
DisasterAlert Net combines multi-hazard composite scoring with Dijkstra's shortest-path algorithm penalizing flooded, wind-damaged, or seismically unsafe roads to guide safe evacuation.
## 2. Viva Q&As (15)
1. **Why Dijkstra over BFS?** Road segments have unequal distances and hazard penalties. 2. **Time complexity with binary heap?** $O((V+E)\log V)$. 3. **How are hazards avoided?** Adds `+8.0` penalty weight to compromised edges. 4. **Composite risk weights?** Flood 45%, Cyclone 30%, Seismic 25%. 5–15. Graph representation, shelter capacity scaling, real-time IoT gauge inputs, REST design, and `tests/test_app.py` (OK).
