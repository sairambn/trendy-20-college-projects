# GridPulse SolarAI — Project Report & Viva Handbook

## 1. Abstract
Rising electricity tariffs and grid peak stress drive rapid adoption of rooftop solar-plus-storage microgrids. **GridPulse SolarAI** is an offline engineering and financial simulation studio that models 24-hour solar generation vs load dispatch, lithium-ion battery State-of-Charge (SoC) arbitrage, net-metering exports, peak shaving, **25-year NPV/IRR/payback**, and lifetime CO₂ abatement across 8 solar irradiance zones. Built in pure Python 3 with SQLite persistence and inline SVG visualizations, it enables students, solar installers, and campus energy planners to validate sizing decisions without cloud dependencies.

## 2. Problem Statement
Most student solar calculators multiply annual kWh by a flat factor, ignoring hourly mismatch between midday PV peaks and evening domestic loads, battery round-trip losses, inverter/temperature derating, panel degradation, and tariff escalation. A coupled technical-economic simulator is required.

## 3. Existing vs Proposed System
| Feature | Flat Annual Calculators | GridPulse SolarAI (Proposed) |
|---|---|---|
| Time Resolution | Annual average only | 24-hour solar vs load vs battery dispatch |
| Storage Arbitrage | Ignored | SoC clamping (`10%–95%`), `η=0.92` charge/discharge |
| Financial Rigor | Simple payback only | 25-year discounted NPV, bisection IRR, escalation & O&M |
| Sustainability | Rough estimate | Grid-factor CO₂ avoided over 25 years |

## 4. Objectives
1. Recommend optimal rooftop array capacity from monthly consumption and city PSH.
2. Simulate hourly PV, load, grid import/export, and battery SoC profiles.
3. Quantify self-consumption % and evening peak-shaving %.
4. Compute exact 25-year cashflows, NPV, IRR (bisection), and payback period.
5. Persist site quotes in SQLite with full CRUD and CSV export.

## 5. System Architecture
```text
[Browser Dashboard (Form + 24h & 25y Inline SVG Charts)]
                     │ REST JSON (/api/*)
                     ▼
[Python ThreadingHTTPServer (app/server.py)]
   ├── City Irradiance & Recommended kW Sizer
   ├── 24-Hour Battery Dispatch & SoC Simulator
   ├── 25-Year Cashflow, NPV & Bisection IRR Solver
   └── CO2 Offset & Portfolio Aggregator
                     │ SQLite
                     ▼
[data/gridpulse.db: quotes]
```

## 6. Core Algorithms & Mathematical Formulas
1. **Recommended Array Sizing**: $P_{\text{rec}} = \frac{E_{\text{monthly}} / 30}{\text{PSH} \times PR}$, with Performance Ratio $PR = 0.78$.
2. **Battery SoC Transition**: $SoC_{t+1} = \min(0.95C, SoC_t + \eta P_{\text{chg}})$ and $SoC_{t+1} = \max(0.10C, SoC_t - P_{\text{dis}}/\eta)$, $\eta = 0.92$.
3. **25-Year Cashflow**: $CF_t = S_1 (1 - d)^{t-1}(1 + e)^{t-1} - 0.01 \cdot \text{CAPEX}_{\text{net}}$, where $d=0.5\%$/yr degradation, $e=4\%$/yr tariff escalation.
4. **NPV & IRR**: $\text{NPV} = \sum_{t=0}^{25} \frac{CF_t}{(1+r)^t}$; IRR solved via 60-iteration bisection on $\text{NPV}(\text{IRR})=0$.
5. **Carbon Offset**: $\text{CO}_2\text{ (t)} = \sum E_t \times 0.82 / 1000$.

## 7. Database Schema
- `quotes`: `id`, `site_name`, `city`, `monthly_kwh`, `array_kw`, `battery_kwh`, `tariff_inr`, `subsidy_pct`, `net_capex_inr`, `year1_savings_inr`, `payback_years`, `irr_pct`, `co2_saved_tons_25y`, `result_json`, `created_at`.

## 8. Testing & Verification
Verified via `python -m unittest discover -s tests` (**OK**): confirms 24-hour dispatch vector, 25-year cashflow horizon, positive IRR and CO₂ savings, SQLite quote persistence, deletion, and live HTTP API round-trip.

## 9. Conclusion & Future Scope
GridPulse SolarAI delivers a practical, visually engaging microgrid engineering workbench suitable for both academic defense and commercial rooftop quoting. Future upgrades include live NASA POWER irradiance APIs, tilt/shading geometry losses, and time-of-use MILP battery optimization.

## 10. References (IEEE)
1. J. A. Duffie and W. A. Beckman, *Solar Engineering of Thermal Processes*, 4th ed., Wiley, 2013.
2. Central Electricity Authority (India), *CO₂ Baseline Database for the Indian Power Sector*, 2024.
3. NREL, *System Advisor Model (SAM) Technical Reference*, Golden, CO, 2023.

## 11. 15 Viva Questions & Answers
1. **What is Peak Sun Hours (PSH)?** Equivalent hours per day delivering 1,000 W/m² solar irradiance.
2. **What is Performance Ratio (PR)?** Ratio of real AC yield to nominal DC rating accounting for inverter, wiring, dust, and temperature losses (`~0.78`).
3. **Why clamp lithium-ion SoC between 10% and 95%?** Prevents deep-discharge degradation and overcharge thermal stress, extending cycle life.
4. **What is battery round-trip efficiency?** Charge × discharge efficiency ($\eta^2 = 0.92^2 \approx 84.6\%$).
5. **What is self-consumption ratio?** Percentage of solar energy used directly or via battery rather than exported to the grid.
6. **What is peak shaving?** Discharging stored midday solar during evening demand peaks to cut maximum grid draw.
7. **How does net metering work?** Surplus daytime exports earn feed-in credit offsetting grid imports.
8. **What is NPV?** Present value of all 25-year net cash inflows minus upfront net CAPEX.
9. **What is IRR?** Discount rate that makes NPV equal to zero — higher than borrowing cost means profitable.
10. **Why use bisection to solve IRR?** Robustly converges in 60 steps without Newton–Raphson derivative divergence.
11. **What panel degradation rate is modeled?** 0.5% per year, matching Tier-1 monocrystalline warranties.
12. **How does government subsidy impact payback?** Directly reduces net CAPEX, cutting payback period substantially.
13. **What emission factor is used for CO₂ savings?** `0.82 kg CO₂/kWh` grid baseline intensity.
14. **Why SQLite instead of a cloud DB?** Guarantees reliable offline demos during college viva exams.
15. **How can this scale commercially?** Add PDF proposal generation, roof-polygon satellite area drawing, and GST invoicing.
