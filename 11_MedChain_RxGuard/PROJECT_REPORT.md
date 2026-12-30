# MedChain RxGuard — Project Report & Viva Handbook

## 1. Abstract
Adverse drug events from polypharmacy and unflagged allergies are a major preventable cause of hospital admissions. **MedChain RxGuard** implements a graph-based clinical decision-support system checking pairwise drug–drug interactions (DDIs), class-level allergy cross-reactivity, renal eGFR limits, and geriatric Beers Criteria cautions. Results render as an interactive SVG interaction graph with a 0–100 safety score and printable Rx slip.

## 2. Problem Statement
Handwritten or disconnected e-prescriptions fail to cross-check newly added drugs against existing chronic regimens, kidney function, or drug-class allergies.

## 3. Existing vs Proposed System
| Aspect | Manual Recall | MedChain RxGuard (Proposed) |
|---|---|---|
| DDI Detection | Prone to human oversight | Automated $O(k^2)$ graph edge check |
| Class Allergies | Single drug only | Cross-reactivity map (`penicillin`, `nsaid`, `sulfa`) |
| Patient Context | Ignored | Integrates Age (Beers Criteria) & eGFR renal cutoff |

## 4. Core Algorithms & Scoring
- **Graph Construction**: Vertices $V = \text{drugs}$, Edges $E = \{(u,v,\text{sev})\}$ matched against pharmacological matrix.
- **Safety Score**: $\text{Score} = \max(0, 100 - \sum w_{\text{sev}})$, with weights `CONTRAINDICATED=45`, `MAJOR=28`, `MODERATE=14`, `MINOR=5`.
- **Status Classification**: `UNSAFE`, `HIGH_RISK`, `CAUTION`, or `SAFE`.

## 5. Database Schema & Verification
SQLite `prescriptions` table stores patient age, eGFR, drugs, allergies, score, and status. Verified via `tests/test_app.py` including live HTTP API checks (**OK**).

## 6. References (IEEE)
1. American Geriatrics Society, *AGS Beers Criteria for Potentially Inappropriate Medication Use in Older Adults*, 2023.
2. D. S. Wishart et al., "DrugBank 5.0: a major update to the DrugBank database," *Nucleic Acids Research*, 2018.

## 7. 15 Viva Questions & Answers
1. **What is a Drug–Drug Interaction (DDI)?** Pharmacokinetic/pharmacodynamic modification when two drugs coexist.
2. **Why is warfarin + aspirin `MAJOR`?** Additive bleeding risk combining anticoagulant + antiplatelet effects.
3. **Why flag clopidogrel + omeprazole?** CYP2C19 inhibition prevents clopidogrel activation; pantoprazole is safer.
4. **Why check eGFR for metformin?** eGFR `< 30 mL/min` raises risk of fatal lactic acidosis.
5. **What is simvastatin + clarithromycin risk?** Severe rhabdomyolysis via CYP3A4 blockade (`CONTRAINDICATED`).
6. **What is Beers Criteria?** Clinical list of risky medications in adults aged ≥65.
7. **What is class cross-reactivity?** Allergy to one class member (e.g., NSAID) flags related drugs (`ibuprofen`, `aspirin`).
8. **How is the SVG graph positioned?** Circular trig layout `(cx + r cos θ, cy + r sin θ)`.
9. **Time complexity of pairwise DDI check?** $O(k^2)$ for $k$ prescribed medications.
10. **What is polypharmacy?** Taking ≥5 concurrent drugs, steeply raising interaction probability.
11. **How is alert fatigue reduced?** Severity tiers separate critical stops from minor monitoring advisories.
12. **What is serotonin syndrome?** Life-threatening excess serotonin risk (e.g., `sertraline` + `tramadol`).
13. **Is this a diagnostic replacement?** No — clinical decision support; physician retains final authority.
14. **Why SQLite?** Zero-install clinic audit log for offline viva presentation.
15. **Future scope?** HL7 FHIR / ABDM integration, RxNorm API sync, and dosage weight calculation.
