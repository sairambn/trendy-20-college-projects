# CarbonTrack ESG — Project Report & Viva Handbook

## 1. Abstract
Mandatory sustainability disclosures (SEBI BRSR, EU CSRD, CDP) require organizations to quantify Scope 1, 2, and 3 greenhouse gas emissions accurately. **CarbonTrack ESG** implements a GHG Protocol-aligned carbon accounting ledger, emissions-intensity scorer, and interactive 2026–2040 decarbonization pathway planner in pure Python 3 + SQLite.

## 2. Problem Statement
Manual spreadsheet trackers mix inconsistent emission factors, omit indirect Scope 3 sources (cloud compute, freight, business travel), and fail to translate carbon totals into costed abatement actions.

## 3. Existing vs Proposed System
| Aspect | Spreadsheets | CarbonTrack ESG (Proposed) |
|---|---|---|
| Scope Coverage | Often Scope 1–2 only | Full Scope 1, 2 & 3 factor library (12 activities) |
| Actionability | Reporting only | Costed abatement levers (`₹/tCO₂e`) + 2040 curve |
| Transparency | Error-prone formulas | Audited SQLite ledger + CSV export |

## 4. Core Algorithms & Formulas
1. **Activity Emissions**: $E_{\text{tCO}_2e} = \frac{Q \times EF}{1000}$.
2. **Intensity Metrics**: Per employee $I_e = E_{\text{total}} / N_{\text{emp}}$; per revenue crore $I_r = E_{\text{total}} / R_{\text{cr}}$.
3. **Abatement Pathway**: $E(y) = E_0 - E_{\text{abated}} \cdot \frac{y - 2026}{Y_{\text{target}} - 2026}$.
4. **Trees Equivalent**: $E_{\text{total}} \times 46$ mature trees/year.

## 5. System Architecture & Schema
`emissions` table (`id`, `facility`, `period`, `activity_key`, `label`, `scope`, `unit`, `quantity`, `kg_per_unit`, `tco2e`, `created_at`) served via `ThreadingHTTPServer` to an offline SVG-chart SPA.

## 6. Testing & Verification
`python -m unittest discover -s tests` (**OK**): verifies Scope 2 calculation accuracy (`1000 kWh → 0.82 tCO₂e`), aggregate inventory, abatement plan reductions, and live HTTP API.

## 7. References (IEEE)
1. WRI & WBCSD, *The Greenhouse Gas Protocol: A Corporate Accounting and Reporting Standard*, rev. ed.
2. UK DEFRA, *Government Conversion Factors for Greenhouse Gas Company Reporting*, 2024.
3. SEBI, *Business Responsibility and Sustainability Reporting (BRSR) Framework*, India.

## 8. 15 Viva Questions & Answers
1. **Define Scope 1, 2, and 3.** Direct fuel/leaks (S1), purchased energy (S2), indirect value-chain (S3).
2. **Why is R410A refrigerant factor 2,088 kg/kg?** Its 100-year Global Warming Potential (GWP) is 2,088× higher than CO₂.
3. **What is CO₂e?** Carbon dioxide equivalent normalizing CH₄, N₂O, and HFCs to CO₂ warming impact.
4. **Why include cloud compute in Scope 3?** Third-party data-center electricity is indirect upstream emission.
5. **What is marginal abatement cost?** INR spent per tonne of CO₂e avoided (`₹/tCO₂e`).
6. **Why normalize by employees/revenue?** Allows fair year-over-year comparison as a company grows.
7. **What are residual emissions?** Hard-to-abate emissions left after reduction levers (require carbon offsets).
8. **What is the trees equivalent assumption?** ~21.7 kg CO₂ absorbed/year per mature tree (~46 trees/tonne).
9. **What is SEBI BRSR?** India's mandatory ESG reporting standard for top 1,000 listed companies.
10. **How is the ESG grade assigned?** Penalizes high intensity/employee while rewarding Scope 3 disclosure completeness.
11. **Why SQLite?** Zero-install, ACID-compliant ledger suitable for offline viva demos.
12. **How are emission entries added dynamically?** Via `POST /api/entries`, instantly updating SVG scope bars and pathway.
13. **What is the Business-as-Usual line?** Flat dashed baseline assuming zero decarbonization action.
14. **Security measures?** Parameterized SQL queries and HTML-escaped UI rendering.
15. **Future scope?** Utility-bill OCR ingestion, supplier portal APIs, and Science Based Targets (SBTi) validation.
