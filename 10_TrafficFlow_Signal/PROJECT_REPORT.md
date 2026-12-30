# TrafficFlow Signal — Project Report & Viva Handbook

## 1. Abstract
Fixed-timer traffic lights waste green intervals on empty approaches while rush-hour queues spill across intersections. **TrafficFlow Signal** implements **Webster's (1958) optimal cycle length and green-split model**, compares adaptive delay against a 90s fixed controller, supports emergency ambulance green-corridor preemption, and visualizes vehicle flow on a live 4-way HTML5 Canvas simulator.

## 2. Problem Statement
Urban congestion increases fuel waste, commuter delay, and ambulance transit times. Static timers cannot adapt to asymmetric morning/evening directional surges.

## 3. Core Algorithms & Formulas
1. **Critical Flow Ratio**: $y_p = q_p / s$, $Y = y_{NS} + y_{EW}$ (clamped $\le 0.88$).
2. **Webster's Optimal Cycle**: $C_0 = \frac{1.5L + 5}{1 - Y}$, clamped to $[40, 140]$ s.
3. **Proportional Green Split**: $g_p = (C_0 - L) \cdot \frac{y_p}{Y}$.
4. **Webster Delay**: $d = \frac{C(1-\lambda)^2}{2(1-\lambda x)} + \frac{x^2}{2q(1-x)}$ where $\lambda = g/C$ and $x = q/(s\lambda)$.
5. **Emergency Preemption**: Overrides signal split to grant immediate 50s green to the ambulance corridor.

## 4. Database Schema & Verification
SQLite `snapshots` stores scenario logs (`scenario`, `flows_json`, `emergency_lane`, `cycle_s`, `avg_adaptive_delay_s`, `delay_reduction_pct`). Verified by `tests/test_app.py` (**OK**).

## 5. References (IEEE)
1. F. V. Webster, "Traffic Signal Settings," Road Research Technical Paper No. 39, HMSO, London, 1958.
2. Transportation Research Board, *Highway Capacity Manual (HCM)*, 6th ed., 2016.

## 6. 15 Viva Questions & Answers
1. **What is saturation flow rate?** Maximum discharge rate (~1,800 vehicles/hr/lane) under continuous green.
2. **What is lost time $L$?** Startup delay plus yellow/all-red clearance time per cycle.
3. **Why clamp $Y \le 0.88$?** Prevents denominator $1-Y \to 0$ causing infinite cycle length.
4. **What is degree of saturation $x$?** Ratio of arrival flow to effective lane capacity.
5. **How does Emergency Preemption work?** Immediately allocates 50s green to the ambulance direction (`N/S` or `E/W`).
6. **What is the baseline fixed controller?** 90s cycle with 41s equal green splits.
7. **How is queue length estimated?** Arrival rate × red duration: $(q/3600)(C_0 - g_k)$.
8. **Why HTML5 Canvas?** Smooth 60fps vehicle animation without external libraries.
9. **What real sensors feed this in production?** Inductive loops, radar, or YOLOv8 CCTV vehicle counters.
10. **What is a green wave?** Offset synchronization across adjacent intersections for platoon progression.
11. **Why pair N/S and E/W?** Standard conflict-free two-phase intersection model.
12. **Time complexity?** $O(1)$ arithmetic per signal recalculation.
13. **What is delay reduction %?** Flow-weighted comparison `(d_fixed - d_adaptive)/d_fixed × 100`.
14. **Why store snapshots in SQLite?** Enables offline scenario comparison logs for the examiner.
15. **Future scope?** Multi-intersection reinforcement learning (PPO/DQN) + V2X ambulance GPS beacons.
