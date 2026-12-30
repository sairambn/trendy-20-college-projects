# TrafficFlow Signal — Project Report & Viva Handbook
## 1. Abstract
Adaptive traffic signal control reduces urban intersection delay, fuel burn, and emergency response times compared to fixed-timer signals using Webster's optimal cycle length equation.
## 2. Core Formula
$C_0 = \frac{1.5L + 5}{1 - Y}$, $Y = y_{NS} + y_{EW}$, green split $g_i = (C_0 - L)\frac{y_i}{Y}$. Delay computed via Webster's uniform + overflow queue delay equation.
## 3. References (IEEE)
1. F. V. Webster, "Traffic Signal Settings," Road Research Technical Paper No. 39, HMSO, 1958.
## 4. 15 Viva Q&As
1. **What is $Y$ in Webster's formula?** Sum of critical phase flow ratios ($q_i / s_i$).
2. **What is lost time $L$?** Startup reaction + yellow/all-red clearance time per cycle.
3. **Why clamp $Y \le 0.88$?** Prevents cycle length exploding to infinity at oversaturation.
4. **What is saturation flow?** Maximum discharge rate (~1,800 veh/hr/lane).
5. **How does Emergency Preemption work?** Forces 50s green on the ambulance corridor immediately.
6. **What is fixed-time disadvantage?** Wastes green on empty lanes while peak lanes spill back.
7. **How is queue length estimated?** Arrival rate × red time (`q * (C - g)`).
8. **Why canvas animation?** Visually demonstrates vehicles stopping on red and clearing on green.
9. **What is delay reduction %?** Weighted average delay comparison between 90s fixed vs Webster adaptive.
10. **How are snapshots saved?** SQLite table `snapshots`.
11. **What sensor feeds real deployments?** Inductive loops, YOLOv8 CCTV counters, or radar.
12. **What is green wave?** Coordinating adjacent intersections for continuous platoon flow.
13. **Why use two critical phases?** Pairs opposite movements (N/S and E/W) safely.
14. **Time complexity?** $O(1)$ per optimization tick.
15. **Future scope?** Multi-intersection RL (PPO/DQN) + ambulance GPS V2X.
