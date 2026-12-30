# PROJECT REPORT: NeuroTriage AI

**Title:** NeuroTriage AI — Explainable Emergency Triage & Early Deterioration Predictor  
**Domain:** HealthTech · Clinical Decision Support · Explainable AI (XAI)  
**Target Programs:** B.Tech (CSE / AI & DS / Data Science / IT) · MCA  
**Technology Stack:** Pure Python 3 Standard Library, SQLite (WAL), HTML5, CSS3, Inline SVG, Vanilla ES6 JavaScript  
**Default Port:** `8101` · **External Dependencies:** None (`0` pip packages, `0` CDNs)

---

## 1. Abstract

Emergency Departments (EDs) routinely face severe overcrowding, high patient acuity variance, and cognitive overload among triage nurses. Under-triage of critically ill patients (such as early sepsis, acute coronary syndrome, or acute stroke) can delay life-saving interventions, while opaque "black-box" machine learning models fail to earn clinician trust in safety-critical environments. **NeuroTriage AI** addresses both challenges by presenting a lightweight, 100% offline, explainable emergency triage and early deterioration prediction platform.

The system integrates four transparent analytical layers implemented purely in Python 3 standard library modules: (1) the standardized **Royal College of Physicians NEWS2 (National Early Warning Score 2)** physiological scoring protocol supporting both **Scale 1** and **COPD/Hypercapnic Scale 2**, (2) a **clause-aware negation-sensitive chief-complaint NLP matcher** covering high-risk clinical red flags, (3) a **hybrid Emergency Severity Index (ESI Level 1–5) classifier**, and (4) an **additive log-odds Explainable AI (XAI) attribution engine** that decomposes every patient's 24-hour deterioration probability (`σ(z) = 1 / (1 + e⁻ᶻ)`) into human-readable signed contributions. Persistent storage in SQLite (`WAL` mode) records longitudinal vital signs and an immutable clinician override audit trail. On the seeded 12-case clinician-labeled evaluation cohort across ESI 1–5, NeuroTriage AI achieves **75.0% exact ESI agreement**, **100.0% within-1-level accuracy**, **0.0% under-triage**, **100.0% high-acuity sensitivity (ESI 1–2)**, **0.9217 quadratic weighted Cohen's Kappa (`κ`)**, and **13/13 passing automated unit and live HTTP integration tests**.

---

## 2. Problem Statement

Conventional emergency triage workflows rely heavily on manual mental calculation of physiological early warning scores and subjective interpretation of free-text complaints. This introduces three major operational risks:

1. **Silent Deterioration & Cognitive Load:** Nurses simultaneously enter vitals, read symptoms, track comorbidities, and assign acuity under time pressure, leading to missed compounding abnormalities (e.g., rising respiration rate paired with borderline hypotension and new confusion).
2. **Negation & Hypercapnia Errors:** Naive keyword scanners falsely escalate phrases such as *"no chest pain"*, while generic SpO₂ thresholds mis-score COPD patients with chronic hypercapnic respiratory failure whose target saturation is 88–92%.
3. **Lack of Trust in Black-Box AI:** Deep neural networks output raw probability numbers without explaining *why* a patient was escalated, making them difficult to audit, defend in medico-legal reviews, or safely override by an attending physician.

---

## 3. Existing System vs. Proposed System

| Dimension | Existing / Traditional Systems | NeuroTriage AI (Proposed System) |
|---|---|---|
| **Scoring Protocol** | Manual paper/EHR lookup tables; prone to arithmetic error | Automated RCP NEWS2 (Scale 1 & COPD Scale 2) with single-parameter `=3` urgent rule |
| **Free-Text Complaints** | Unparsed prose or naive keyword alerts triggering false alarms | Clause-aware, negation-sensitive clinical red-flag NLP matcher |
| **Explainability (XAI)** | None (manual) or opaque probability score (black-box ML) | Exact additive log-odds waterfall (`b₀ + Σφᵢ`), plain-English rationale & actions |
| **Longitudinal Trends** | Isolated point-in-time vitals entries | Multi-reading SQLite timeline with inline SVG sparklines & NEWS2 delta (`▲/▼`) |
| **Governance & Safety** | No structured audit trail for triage level changes | Human-in-the-loop clinician override form with immutable audit log |
| **Deployment Footprint** | Heavy GPU/cloud dependencies or licensed vendor suites | Zero external packages, zero CDNs, SQLite WAL, runs 100% offline on any laptop |
| **Validation Transparency** | Rarely exposes confusion matrix or kappa in live UI | Live 5×5 confusion matrix, binary high-acuity gate, macro-F1 & weighted `κ` |

---

## 4. Objectives

1. Implement a **clinically faithful NEWS2 scoring engine** (0–20 range) supporting both standard oxygenation (Scale 1) and hypercapnic COPD patients (Scale 2).
2. Build a **lightweight negation-aware NLP rule engine** detecting red-flag symptom categories without false positives from negated clauses.
3. Combine physiological severity, red flags, demographics, comorbidities, and pain into a **hybrid ESI Level 1–5 classifier** with zero under-triage bias on critical presentations.
4. Provide **exact, mathematically auditable XAI attributions** and logistic deterioration probabilities visualized through interactive inline SVG waterfall charts.
5. Maintain **longitudinal vitals history**, **clinician override auditing**, **real-time cohort validation metrics**, **CSV export**, and **print-ready reports** in an offline-first web application.
6. Verify reliability via an automated **`unittest` suite** spanning clinical edge cases, database CRUD, and live HTTP REST API round-trips.

---

## 5. System Architecture

### 5.1 High-Level ASCII Architecture

```text
+-----------------------------------------------------------------------+
|                     PRESENTATION LAYER (Browser)                      |
|  static/index.html  |  static/styles.css  |  static/app.js            |
|  [Queue + Sparklines] [Live Predictor + XAI SVG] [Analytics/CM] [Ref] |
+-----------------------------------+-----------------------------------+
                                    | HTTP / JSON (REST API, Port 8101)
                                    v
+-----------------------------------------------------------------------+
|                APPLICATION / API LAYER (app/server.py)                |
|  ThreadingHTTPServer  |  Security Headers  |  Path-Traversal Guard    |
|  /api/predict  /api/patients  /api/dashboard  /api/metrics  /export   |
+-------------------+-----------------------------------+---------------+
                    |                                   |
                    v                                   v
+-----------------------------------+   +-------------------------------+
|    CLINICAL ENGINE (app/engine.py)|   |   DATA LAYER (app/db.py)      |
|  - NEWS2 (Scale 1 & COPD Scale 2) |   |  SQLite (WAL, Foreign Keys)   |
|  - Negation-Aware Red-Flag NLP    |   |  Tables:                      |
|  - Hybrid ESI 1-5 Classifier      |   |   * patients                  |
|  - Additive XAI Log-Odds Model    |   |   * vitals_history            |
|  - Logistic Deterioration Model   |   |   * override_audit            |
|  - 5x5 CM & Weighted Kappa        |   |  Auto-seed 12 realistic cases |
+-----------------------------------+   +-------------------------------+
```

### 5.2 Mermaid Data-Flow Diagram

```mermaid
flowchart LR
    A["Triage Nurse Input (Vitals + Complaint + Comorbidities)"] --> B["Normalization & Validation"]
    B --> C["NEWS2 Scorer (Scale 1 / Scale 2)"]
    B --> D["Negation-Aware Red-Flag NLP"]
    C --> E["Additive XAI Log-Odds Engine (b0 + sum phi_i)"]
    D --> E
    B --> E
    E --> F["Logistic Sigmoid Deterioration P(det)"]
    C --> G["Hybrid ESI 1-5 Classifier"]
    D --> G
    F --> G
    G --> H["SQLite Persistence (patients, vitals_history)"]
    E --> I["SVG Waterfall Chart + Plain-English Actions"]
    H --> J["Clinician Override Audit & Validation Metrics"]
```

---

## 6. Modules Description

1. **Clinical & XAI Engine (`app/engine.py`):** Pure functional computation module. Contains `compute_news2()`, `analyze_chief_complaint()`, `assess_patient()`, `compute_validation_metrics()`, reference metadata (`ESI_META`, `COMORBIDITY_OPTIONS`), and `SAMPLE_PRESETS`. Zero I/O side effects, making it directly unit-testable.
2. **Persistence & Analytics Layer (`app/db.py`):** Manages SQLite connection lifecycle via a `@contextmanager` ensuring deterministic handle closure on Windows and POSIX. Implements `WAL` mode, foreign key cascades, idempotent 12-patient seeding (33 longitudinal vitals readings + 2 audited clinician overrides), CRUD helpers, dashboard aggregation, and RFC-4180 formula-safe CSV export.
3. **HTTP Server & REST Router (`app/server.py`):** Built on `http.server.ThreadingHTTPServer`. Serves static assets securely (preventing `../` traversal), enforces 2 MB request body limits, returns strict JSON errors (`400`/`404`/`500`) without leaking stack traces, and adds security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`).
4. **Offline Clinical SPA (`static/`):** Four-tab responsive interface featuring crisp clinical typography, tabular monospace vitals, live debounced predictions, and zero-dependency inline SVG charts (radial NEWS2 gauge, XAI waterfall, vitals sparklines, ESI donut chart, and safety bar chart). Includes `@media print` styling for hospital handoff sheets.
5. **Automated Test Suite (`tests/test_app.py`):** 13 `unittest` test cases validating NEWS2 clinical boundaries, NLP negation, ESI levels 1–5, XAI mathematical additivity, confusion-matrix math, isolated temp-DB CRUD, CSV injection neutralization, and full live HTTP API round-trips on ephemeral port `0`.

---

## 7. Exact Mathematical Formulations & Algorithms

### 7.1 NEWS2 Scoring (0–20)
Each of the 7 physiological parameters yields an integer sub-score `s_k ∈ {0, 1, 2, 3}` (supplemental O₂ ∈ `{0, 2}`):

```text
NEWS2 = s_RR + s_SpO2(scale) + s_O2 + s_SBP + s_HR + s_ACVPU + s_Temp
```

- **SpO₂ Scale 2 (COPD/Hypercapnic):** Target window `88–92%` scores `0`; `≥93%` scores `0` on room air, or `+1` (`93–94%`), `+2` (`95–96%`), `+3` (`≥97%`) when on supplemental oxygen to warn against hypercapnic respiratory acidosis.
- **Escalation Trigger:** Total `≥7` = High Risk; `5–6` = Medium Risk; any single vital scoring `3` with total `<5` = Low-Medium (urgent ward review).

### 7.2 Negation-Aware Chief-Complaint NLP
For each regex match at character offset `m`, the engine isolates the **same clause** (splitting on `. ; : ! ? but however`) and inspects the **preceding 4 tokens** against the negation lexicon `{no, not, denies, denied, without, negative, absent, none, never, rules, ruled}`. Negated matches are recorded in `negated_flags` and excluded from risk summation.

### 7.3 Additive XAI Log-Odds Attribution (SHAP-Style)
Starting from cohort baseline log-odds intercept `b₀ = -2.65` (corresponding to `σ(-2.65) ≈ 6.6%` baseline 24h deterioration risk):

```text
z = b₀ + Σ φᵢ(xᵢ)
```

where each `φᵢ` is the signed contribution of a clinical feature:
- Vitals mapped from NEWS2 sub-scores (e.g., `φ_RR = 0.48·s_RR - 0.08·I(s_RR=0)`, `φ_SpO2 = 0.56·s_SpO2 - 0.08·I(s_SpO2=0)`, `φ_SBP = 0.54·s_SBP - 0.08·I(s_SBP=0)`, `φ_HR = 0.42·s_HR - 0.06·I(s_HR=0)`, `φ_Temp = 0.34·s_Temp - 0.04·I(s_Temp=0)`).
- Supplemental oxygen: `+0.52` (on O₂) or `-0.05` (room air).
- Consciousness (`ACVPU`): `+1.25` (`P/U`), `+0.95` (`C/V`), `-0.10` (`A`).
- Single extreme vital (`=3`): `+0.38`.
- NLP red-flag weight capped to `[-0.60, +2.40]`.
- Age bracket (`-0.25` young adult up to `+0.92` for `≥85 yrs`), comorbidity burden capped at `+1.35`, and pain score (`-0.04` to `+0.38`).

### 7.4 Deterioration Probability & Hazard Transform
A numerically stable logistic sigmoid maps linear predictor `z` into calibrated deterioration probability clamped to `[0.005, 0.995]`:

```text
P(deterioration) = σ(z) = 1 / (1 + exp(-z))
```

For comparative survival/hazard benchmarking, an exponential cumulative hazard transform is also reported:

```text
P_hazard(z) = 1 - exp(-exp(z - 0.85))
```

### 7.5 Validation Metrics & Quadratic Weighted Cohen's Kappa
Given confusion matrix `O ∈ ℝ^(5×5)` (rows = clinician ground truth, columns = AI predicted) and expected matrix `Eᵢⱼ = (row_i · col_j) / N`:

```text
Exact Accuracy       = (Σ Oᵢᵢ) / N
Within-1 Accuracy    = (Σ |i - j| ≤ 1  Oᵢⱼ) / N
Sensitivity (ESI 1-2)= TP / (TP + FN)
Specificity (ESI 3-5)= TN / (TN + FP)
F1-Score             = 2 · (Precision · Sensitivity) / (Precision + Sensitivity)
Weighted Kappa (κ)   = 1 - (Σ wᵢⱼ Oᵢⱼ) / (Σ wᵢⱼ Eᵢⱼ),   where wᵢⱼ = (i - j)² / 16
```

---

## 8. Database Schema (`data/neurotriage.db`)

### `patients`
| Column | Type | Constraints / Purpose |
|---|---|---|
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` |
| `mrn` | `TEXT` | `UNIQUE NOT NULL` (e.g., `NT-2026-1001`) |
| `full_name`, `sex`, `chief_complaint`, `status`, `assigned_zone` | `TEXT` | Core clinical & routing fields |
| `age`, `pain_score`, `copd_scale2` | `INTEGER` | Demographics & Scale 2 flag (`0/1`) |
| `comorbidities`, `latest_vitals`, `assessment_json` | `TEXT` | Structured JSON payloads |
| `ground_truth_esi`, `predicted_esi`, `effective_esi`, `clinician_override_esi` | `INTEGER` | Triage levels (`1–5`) for evaluation & governance |
| `news2_score`, `deterioration_prob`, `risk_band` | `INT/REAL/TEXT` | Indexed queue sorting fields |
| `override_reason`, `created_at`, `updated_at` | `TEXT` | UTC ISO-8601 timestamps & override summary |

### `vitals_history`
Stores every longitudinal observation (`rr, spo2, supplemental_o2, sbp, dbp, hr, temp_c, acvpu, pain_score, copd_scale2, news2_score, deterioration_prob, recorded_by, recorded_at`) linked via `FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE`.

### `override_audit`
Immutable log of every human-in-the-loop override (`id, patient_id, previous_esi, new_esi, reason, clinician_name, created_at`).

---

## 9. Test & Validation Results

### 9.1 Automated Test Suite Execution
Command: `python -m unittest discover -s tests -v` (`Python 3.12.10`, Windows) — **Result: 13/13 PASS (1.144 s)**

| # | Test Case | Module | Status |
|---|---|---|---|
| 1 | `test_all_normal_vitals_score_zero` | `TestNEWS2Engine` | PASS |
| 2 | `test_extreme_values_max_score` | `TestNEWS2Engine` | PASS |
| 3 | `test_copd_scale2_hypercapnic_logic` | `TestNEWS2Engine` | PASS |
| 4 | `test_single_red_parameter_risk_band` | `TestNEWS2Engine` | PASS |
| 5 | `test_invalid_acvpu_and_out_of_range_raise` | `TestNEWS2Engine` | PASS |
| 6 | `test_nlp_detects_red_flags_and_handles_negation` | `TestNLPAndESIAndXAI` | PASS |
| 7 | `test_esi_classification_across_levels` | `TestNLPAndESIAndXAI` | PASS |
| 8 | `test_xai_attribution_math_consistency` | `TestNLPAndESIAndXAI` | PASS |
| 9 | `test_perfect_predictions_kappa_one` | `TestValidationMetrics` | PASS |
| 10 | `test_mixed_predictions_confusion_counts` | `TestValidationMetrics` | PASS |
| 11 | `test_seed_contains_twelve_patients_and_overrides` | `TestDatabaseCRUD` | PASS |
| 12 | `test_create_update_vitals_override_delete_and_csv` | `TestDatabaseCRUD` | PASS |
| 13 | `test_end_to_end_api_roundtrip` | `TestLiveHTTPAPI` | PASS |

Frontend JS syntax verification: `node --check static/app.js` → exit code `0`.

### 9.2 Seeded Cohort Validation Metrics (`N = 12` clinician-labeled cases)

| Metric | Observed Value | Clinical Interpretation |
|---|---|---|
| Exact ESI Match Accuracy | **75.0%** (9 / 12) | Strong exact-tier alignment across all 5 ESI levels |
| Within-1 ESI Level Accuracy | **100.0%** (12 / 12) | Meets ED triage tolerance standard on every case |
| Under-Triage Count / Rate | **0 (0.0%)** | Zero missed high-acuity patients |
| Over-Triage Count / Rate | **3 (25.0%)** | Conservative safety-first escalations |
| Quadratic Weighted Kappa (`κ`) | **0.9217** | Almost perfect inter-rater agreement |
| Macro-F1 (5-class) | **0.8076** | Balanced performance across rare & common levels |
| Binary High-Acuity (`ESI 1–2`) | **TP=6, TN=5, FP=1, FN=0** | **Sensitivity 100.0% · Specificity 83.3% · PPV 85.7% · NPV 100.0% · F1 0.9231** |

---

## 10. Conclusion

NeuroTriage AI demonstrates that a clinically rigorous, explainable, and audit-ready emergency triage platform does not require opaque cloud black-box models or bulky dependencies. By coupling RCP NEWS2 scoring (including hypercapnic Scale 2), negation-aware red-flag NLP, exact additive log-odds XAI waterfalls, and human-in-the-loop override governance in a pure Python + SQLite stack, the system delivers immediate interpretability, strong validation safety (`100%` high-acuity sensitivity, `0%` under-triage, `κ = 0.9217`), and effortless offline deployability.

---

## 11. Future Scope

1. **Learned Calibration on MIMIC-IV-ED:** Replace hand-calibrated log-odds weights with regularized logistic regression / XGBoost weights trained on de-identified MIMIC-IV-ED cohorts, retaining the exact additive waterfall UI via TreeSHAP.
2. **HL7 FHIR R4 Integration:** Consume real-time `Observation` and `Encounter` resources from bedside monitors and hospital EHRs.
3. **Speech-to-Triage Intake:** Add offline Whisper ASR to transcribe nurse voice notes directly into the chief-complaint NLP analyzer.
4. **Role-Based Auth & Multi-Bay Sync:** Add JWT/OIDC login with audit attribution tied to authenticated clinician IDs plus WebSocket push alerts for Resuscitation Bays.
5. **Pediatric PEWS & Obstetric MEOWS:** Extend physiological rule modules for pediatric (`<16 yrs`) and maternal triage cohorts.

---

## 12. IEEE-Style References

1. Royal College of Physicians, *National Early Warning Score (NEWS) 2: Standardising the assessment of acute-illness severity in the NHS*, Updated Report, London, U.K.: RCP, Dec. 2017.
2. N. Gilboy, T. Tanabe, D. Travers, and A. M. Rosenau, *Emergency Severity Index (ESI): A Triage Tool for Emergency Department Care, Version 4*, AHRQ Publication No. 12-0014, Rockville, MD, USA, 2012.
3. S. M. Lundberg and S.-I. Lee, "A unified approach to interpreting model predictions," in *Proc. Adv. Neural Inf. Process. Syst. (NeurIPS)*, vol. 30, 2017, pp. 4765–4774.
4. M. Singer *et al.*, "The Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3)," *JAMA*, vol. 315, no. 8, pp. 801–810, Feb. 2016.
5. J. Cohen, "Weighted kappa: Nominal scale agreement provision for scaled disagreement or partial credit," *Psychol. Bull.*, vol. 70, no. 4, pp. 213–220, 1968.
6. A. Rajkomar, J. Dean, and I. Kohane, "Machine learning in medicine," *N. Engl. J. Med.*, vol. 380, no. 14, pp. 1347–1358, Apr. 2019.
7. W. W. Chapman *et al.*, "A simple algorithm for identifying negated findings and diseases in discharge summaries," *J. Biomed. Inform.*, vol. 34, no. 5, pp. 301–310, Oct. 2001.

---

## 13. Viva Questions & Strong Model Answers (15 Q&As)

1. **Why combine NEWS2 with ESI instead of using only NEWS2?**  
   *Answer:* NEWS2 captures physiological instability *right now*, whereas ESI also accounts for clinical presentation and expected resource intensity. For example, a patient with sudden facial droop (Acute Stroke FAST) may have a low NEWS2 score of 1 yet still requires **ESI-2** immediate imaging and thrombolysis evaluation. Combining both prevents dangerous under-triage.

2. **What is the difference between SpO₂ Scale 1 and Scale 2 in NEWS2?**  
   *Answer:* Scale 1 targets `≥96%` for standard patients. Scale 2 is strictly for patients with confirmed hypercapnic respiratory failure (such as chronic COPD), where target SpO₂ is `88–92%`. Giving excessive supplemental O₂ to achieve `≥97%` can suppress hypoxic drive and cause CO₂ narcosis, so Scale 2 uniquely penalizes *high* oxygen saturation only when receiving supplemental O₂.

3. **How does your XAI engine differ from black-box neural networks?**  
   *Answer:* It is *intrinsically explainable*. The linear predictor is an exact sum `z = b₀ + Σφᵢ`, so the bars on the SVG waterfall chart literally sum to the displayed logit and sigmoid probability — zero approximation error, unlike post-hoc surrogate explainers.

4. **Why is the logistic sigmoid `1 / (1 + e⁻ᶻ)` preferred over raw linear scores?**  
   *Answer:* A raw additive score can fall anywhere in `(-∞, +∞)`. The sigmoid smoothly compresses log-odds into a calibrated probability strictly bounded in `(0, 1)`, handles diminishing returns at extremes, and ensures numerical stability when branched for `z ≥ 0` vs `z < 0`.

5. **How does your system avoid false positives on phrases like "no chest pain"?**  
   *Answer:* Before accepting any regex red-flag match, `_is_negated()` splits the text on clause boundaries (`. ; : ! ? but however`) and checks the 4 preceding tokens against clinical negation cues (`no`, `not`, `denies`, `without`, etc.). Negated terms are explicitly surfaced as "Excluded" chips in the UI for transparency.

6. **Why did you also implement an exponential hazard transform `1 - exp(-e^(z-0.85))`?**  
   *Answer:* In survival analysis and time-to-event clinical modeling, cumulative event risk over a fixed horizon (e.g., 24 hours) is modeled via `1 - exp(-Λ(t))`. Exposing both the logistic sigmoid probability and the complementary log-log/hazard transform lets us cross-check calibration behavior across risk bands.

7. **Why do you report "Within-1 ESI Accuracy" alongside Exact Accuracy?**  
   *Answer:* In emergency medicine literature, ESI is an ordinal scale with legitimate inter-nurse boundary subjectivity (e.g., borderline ESI-2 vs ESI-3). Published ED triage studies evaluate both exact agreement and within-1-level agreement, alongside quadratic weighted Cohen's Kappa.

8. **What is Quadratic Weighted Cohen's Kappa (`κ`) and why is it `0.9217`?**  
   *Answer:* Unlike simple accuracy, weighted `κ` corrects for chance agreement and applies squared distance penalty `wᵢⱼ = (i - j)² / 16`. A mistake of 3 levels (e.g., ESI-1 vs ESI-4) is penalized 9× harder than a 1-level error. Our cohort has 0 under-triage and every disagreement is only 1 level away, yielding `κ = 0.9217`.

9. **In medical triage, why is Sensitivity more critical than Specificity for ESI 1–2?**  
   *Answer:* A False Negative (under-triaging a septic shock or MI patient to ESI-3) can result in preventable mortality. A False Positive (safe over-triage) costs additional nurse attention but protects life. Our engine achieves **100% high-acuity sensitivity (FN = 0)**.

10. **Why is the Clinician Override Audit Log essential in real hospitals?**  
    *Answer:* AI is a *decision-support* tool, never an autonomous authority. When a physician integrates bedside cues (e.g., ultrasound, ECG, patient appearance) and changes ESI-3 to ESI-2, the system logs `previous_esi`, `new_esi`, `reason`, `clinician_name`, and UTC timestamp immutably for medico-legal accountability and future retraining.

11. **Why did you choose SQLite in WAL mode instead of MongoDB or PostgreSQL?**  
    *Answer:* Zero-setup offline reliability, ACID transactions, foreign-key integrity (`ON DELETE CASCADE`), and concurrent reads alongside writes via `PRAGMA journal_mode=WAL`. On an air-gapped exam laptop or rural clinic PC, it works instantaneously with zero background services.

12. **How did you prevent security vulnerabilities (XSS, SQLi, Path Traversal, CSV Injection)?**  
    *Answer:* Every SQL query uses parameterized `?` placeholders (no string interpolation); all dynamic HTML in `app.js` passes through `esc()`; static file serving validates `target.relative_to(root)`; and CSV exports prefix formula starters (`= + - @`) with a single quote `'`.

13. **What happens in the database when a new vitals reading is added?**  
    *Answer:* `POST /api/patients/<id>/vitals` validates bounds, inserts a timestamped row into `vitals_history`, recalculates NEWS2, XAI attributions, and deterioration probability using the patient's age/comorbidities/complaint, updates the `patients` table atomically, and preserves any active clinician override.

14. **Why is there a `single_red_score` check in NEWS2?**  
    *Answer:* Per RCP guidelines, a single extreme physiological parameter scoring `3` (e.g., HR 135 bpm alone, total NEWS2 = 3) warrants *Low-Medium* urgent ward clinician review rather than routine 4–6 hourly nursing checks.

15. **How would you scale this architecture to a 50-bed hospital or SaaS deployment?**  
    *Answer:* Swap `ThreadingHTTPServer` for Gunicorn/Uvicorn + FastAPI, migrate SQLite to PostgreSQL with connection pooling (the schema translates 1:1), add RBAC/OIDC authentication, train weights on MIMIC-IV-ED, and ingest HL7 FHIR `Observation` streams over TLS.
