# CarbonTrack ESG — Project Report & Viva Handbook
## 1. Abstract
CarbonTrack ESG automates corporate Scope 1 (direct fuel/refrigerant), Scope 2 (purchased electricity/cooling), and Scope 3 (travel, cloud, freight, waste) carbon accounting with interactive abatement levers and net-zero trajectory forecasting.
## 2. Core Formula
$E_{\text{tCO}_2e} = \frac{Q \times EF}{1000}$, intensity per employee $I_e = \frac{\sum E}{N_{\text{emp}}}$, abatement residual $R = E_{\text{total}} - \sum_{l \in L} E_{s(l)} \cdot r_l$.
## 3. Verification
Automated `tests/test_app.py` checks Scope 1/2/3 math, net-zero abatement plan, SQLite seed ledger, and live HTTP API (OK).
## 4. IEEE References
1. WRI & WBCSD, *The Greenhouse Gas Protocol: A Corporate Accounting and Reporting Standard*.
2. DEFRA, *UK Government GHG Conversion Factors for Company Reporting*, 2024.
## 5. 15 Viva Q&As
1. **Difference between Scope 1, 2, and 3?** Direct fuel/leaks (S1), purchased power (S2), indirect value-chain activities (S3).
2. **Why is refrigerant R410A factor so high (2088)?** High Global Warming Potential (GWP) relative to CO₂ over 100 years.
3. **What is tCO₂e?** Metric tonnes of CO₂ equivalent normalizing all GHGs to CO₂ warming impact.
4. **Why include cloud compute in Scope 3?** Data center electricity is indirect upstream supply-chain emission.
5. **What is an abatement lever?** Actionable intervention (solar PPA, EV fleet) with quantified % cut and cost/tonne.
6. **What is emissions intensity?** Footprint normalized by employees or revenue to compare growing companies fairly.
7. **How is the ESG grade computed?** Penalizes high intensity/employee while rewarding Scope 3 disclosure completeness.
8. **What is the trees equivalent factor?** ~46 mature trees absorb ~1 tCO₂e/year (~21.7 kg each).
9. **What is residual emission?** Hard-to-abate emissions remaining after decarbonization levers (require verified offsets).
10. **Why GHG Protocol?** Global de-facto standard aligning with SEBI BRSR, CSRD, and CDP reporting.
11. **How is data persisted?** SQLite table `emissions`.
12. **What is marginal abatement cost?** Cost in INR per tonne of CO₂e avoided (`₹/tCO₂e`).
13. **Why show a linear pathway to 2040?** Visualizes Business-as-Usual vs Science-Based target trajectory.
14. **How is CSV export secured?** Standard headers + parameterized SQLite inserts.
15. **Future scope?** Automated electricity bill OCR + supplier Scope 3 API integration.
