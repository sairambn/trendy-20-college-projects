# GridPulse SolarAI — Project Report & Viva Handbook
## 1. Abstract
GridPulse SolarAI models rooftop photovoltaic generation, battery energy storage dispatch, and 25-year financial returns (NPV, IRR, Payback) for residential and campus microgrids.
## 2. Mathematical Model
- Recommended array: $P_{rec} = \frac{E_{daily}}{\text{PSH} \times PR}$, with $PR = 0.78$.
- Battery SoC dispatch: $SoC_{t+1} = SoC_t + \eta P_{chg} - P_{dis}/\eta$ constrained to $[0.1C, 0.95C]$.
- 25-Year Cashflow with 0.5%/yr panel degradation and 4%/yr tariff escalation; IRR solved via bisection (`NPV(IRR)=0`).
- Grid emission factor: `0.82 kg CO₂/kWh`.
## 3. Architecture & Testing
Pure Python `ThreadingHTTPServer` + SQLite (`quotes`) + inline SVG 24h & 25y charts. Verified with `tests/test_app.py` (OK).
## 4. IEEE References
1. J. A. Duffie and W. A. Beckman, *Solar Engineering of Thermal Processes*, Wiley, 2013.
2. CEA India, *CO₂ Baseline Database for the Indian Power Sector*, 2024.
## 5. 15 Viva Q&As
1. **What is Peak Sun Hours (PSH)?** Equivalent hours per day at 1,000 W/m² irradiance.
2. **What is Performance Ratio (PR)?** Ratio of actual to theoretical output accounting for inverter/heat/wiring losses (~0.78).
3. **Why clamp battery SoC between 10% and 95%?** Protects lithium-ion cycle life from deep discharge and overcharging.
4. **What is Net Metering?** Crediting surplus solar exported to the grid against consumed energy.
5. **What is IRR?** Discount rate at which Net Present Value equals zero.
6. **Why use bisection for IRR?** Guarantees convergence for monotonic cashflow streams without derivative instability.
7. **What is Peak Shaving?** Using stored battery energy to reduce maximum evening grid draw.
8. **What is panel degradation?** Typical ~0.5%/year output decline over 25 years.
9. **How is self-consumption calculated?** `(Direct Solar + Battery Discharge) / Total Solar Generated`.
10. **What is NPV?** Sum of discounted future net cashflows minus initial CAPEX.
11. **What does round-trip efficiency mean?** Energy loss during charge+discharge ($\eta^2 \approx 85\%$).
12. **How is CO₂ offset computed?** Total 25-year solar kWh × `0.82 kg/kWh`.
13. **What is subsidy impact?** Directly lowers net CAPEX, shortening payback by ~1–2 years.
14. **Why SQLite?** Zero-setup offline proposal storage.
15. **Future scope?** Live weather API irradiance + MILP time-of-use tariff optimizer.
