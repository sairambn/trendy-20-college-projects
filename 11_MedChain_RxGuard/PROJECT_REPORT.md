# MedChain RxGuard — Project Report & Viva Handbook
## 1. Abstract
Adverse drug events from polypharmacy kill thousands annually. MedChain RxGuard models medications as vertices and pharmacological interactions as weighted edges to flag contraindicated pairs, allergy cross-reactivity, renal toxicity, and geriatric risks before dispensing.
## 2. References & 15 Viva Q&As
1. **What is DDI?** Drug-Drug Interaction altering efficacy or toxicity.
2. **Graph model?** Nodes = prescribed drugs; edges = interaction severity (`MINOR`/`MODERATE`/`MAJOR`/`CONTRAINDICATED`).
3. **What is CYP3A4/CYP2C19 inhibition?** Liver enzyme blockade causing drug accumulation or failed prodrug activation (e.g., clopidogrel + omeprazole).
4. **Why check eGFR?** Metformin risks lactic acidosis when eGFR < 30 mL/min.
5. **What is Beers Criteria?** Clinical list of potentially inappropriate medications for adults aged ≥65.
6. **What is cross-reactivity?** Allergy to a drug class (e.g., NSAIDs) triggers warnings for related drugs.
7. **Pairwise complexity?** $O(k^2)$ for $k$ drugs in a prescription.
8. **Score formula?** `max(0, 100 - sum(severity_weights))`.
9. **How is it clinically useful?** Immediate visual red-edge warning with printable safe Rx slip.
10. **What is polypharmacy?** Concurrent use of 5+ medications increasing DDI probability.
11. **Why SQLite?** Instant offline clinic audit storage.
12. **How to avoid alert fatigue?** Rank alerts by severity tier and highlight actionable alternatives.
13. **Future scope?** FHIR/HL7 integration + RxNorm API sync.
14. **Ethical note?** Decision-support tool — physician retains final clinical judgment.
15. **Test status?** Verified via `tests/test_app.py` (OK).
