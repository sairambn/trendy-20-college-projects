"""
Clinical scoring, red-flag NLP, ESI triage classification, Explainable AI (XAI)
attribution, deterioration probability modeling, and cohort validation metrics.

Pure Python 3 standard library — zero external dependencies.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Reference Metadata
# ---------------------------------------------------------------------------

ESI_META: Dict[int, Dict[str, str]] = {
    1: {
        "level": "1",
        "label": "Resuscitation",
        "short": "ESI-1 Immediate",
        "target_time": "Immediate (0 min)",
        "color": "#DC2626",
        "bg": "#FEF2F2",
        "description": "Life-threatening condition requiring immediate life-saving intervention.",
    },
    2: {
        "level": "2",
        "label": "Emergent",
        "short": "ESI-2 Emergent",
        "target_time": "< 10 minutes",
        "color": "#EA580C",
        "bg": "#FFF7ED",
        "description": "High-risk situation, severe physiological instability, or acute confusion/pain.",
    },
    3: {
        "level": "3",
        "label": "Urgent",
        "short": "ESI-3 Urgent",
        "target_time": "< 30 minutes",
        "color": "#D97706",
        "bg": "#FFFBEB",
        "description": "Stable initially but likely needs multiple diagnostic/therapeutic resources.",
    },
    4: {
        "level": "4",
        "label": "Less Urgent",
        "short": "ESI-4 Less Urgent",
        "target_time": "< 60 minutes",
        "color": "#0284C7",
        "bg": "#F0F9FF",
        "description": "Low-acuity presentation likely requiring one simple resource.",
    },
    5: {
        "level": "5",
        "label": "Non-Urgent",
        "short": "ESI-5 Non-Urgent",
        "target_time": "< 120 minutes",
        "color": "#16A34A",
        "bg": "#F0FDF4",
        "description": "Stable minor complaint requiring no urgent resources.",
    },
}

COMORBIDITY_OPTIONS: Dict[str, Tuple[str, float]] = {
    "cad_hf": ("CAD / Heart Failure", 0.42),
    "copd_asthma": ("COPD / Chronic Asthma", 0.34),
    "ckd": ("Chronic Kidney Disease", 0.32),
    "diabetes": ("Diabetes Mellitus", 0.22),
    "hypertension": ("Hypertension", 0.16),
    "immunocompromised": ("Immunocompromised / Chemo", 0.48),
    "malignancy": ("Active Malignancy", 0.35),
    "prior_stroke": ("Prior Stroke / TIA", 0.28),
    "pregnancy": ("High-Risk Pregnancy", 0.36),
    "liver_disease": ("Chronic Liver Disease", 0.34),
}

# Negation tokens checked within the 4 tokens preceding a matched red flag.
_NEGATION_TOKENS = {
    "no",
    "not",
    "denies",
    "denied",
    "without",
    "negative",
    "absent",
    "none",
    "never",
    "rules",
    "ruled",
}

# Chief-complaint NLP lexicon: category -> config
_RED_FLAG_RULES: List[Dict[str, Any]] = [
    {
        "category": "cardiac_acs",
        "label": "Suspected Acute Coronary Syndrome",
        "severity": "critical",
        "weight": 1.35,
        "esi_cap": 2,
        "patterns": [
            r"\bchest\s+pain\b",
            r"\bcrushing\s+chest\b",
            r"\bchest\s+pressure\b",
            r"\bchest\s+tightness\b",
            r"\bangina\b",
            r"\bmyocardial\s+infarction\b",
            r"\bacute\s+mi\b",
            r"\bstemi\b",
            r"\bnstemi\b",
            r"\bheart\s+attack\b",
            r"\bradiat\w*\s+(?:to\s+)?(?:left\s+)?arm\b",
            r"\bjaw\s+pain\b",
        ],
        "action": "Obtain 12-lead ECG within 10 minutes, cardiac troponin panel, aspirin 300mg if not contraindicated, and continuous telemetry.",
    },
    {
        "category": "stroke_fast",
        "label": "Stroke / FAST Positive",
        "severity": "critical",
        "weight": 1.45,
        "esi_cap": 2,
        "patterns": [
            r"\bstroke\b",
            r"\bfast\s+positive\b",
            r"\bslurred\s+speech\b",
            r"\bfacial\s+droop\b",
            r"\bhemiparesis\b",
            r"\bhemiplegia\b",
            r"\bone[- ]sided\s+weakness\b",
            r"\barm\s+drift\b",
            r"\baphasia\b",
            r"\bdysarthria\b",
            r"\bsudden\s+weakness\b",
            r"\bloss\s+of\s+vision\b",
            r"\bthunderclap\s+headache\b",
        ],
        "action": "Activate Code Stroke immediately, establish Last Known Well time, expedite non-contrast CT head, and check capillary blood glucose.",
    },
    {
        "category": "anaphylaxis",
        "label": "Anaphylaxis / Airway Compromise",
        "severity": "critical",
        "weight": 1.65,
        "esi_cap": 1,
        "patterns": [
            r"\banaphylaxis\b",
            r"\banaphylactic\b",
            r"\bstridor\b",
            r"\bthroat\s+swelling\b",
            r"\btongue\s+swelling\b",
            r"\bangioedema\b",
            r"\bairway\s+obstruction\b",
            r"\bepipen\b",
            r"\bsevere\s+allergic\b",
        ],
        "action": "Prepare IM epinephrine 0.5 mg (1:1000) immediately, secure airway, administer high-flow oxygen, and establish large-bore IV access.",
    },
    {
        "category": "sepsis",
        "label": "Suspected Sepsis / Shock",
        "severity": "critical",
        "weight": 1.40,
        "esi_cap": 2,
        "patterns": [
            r"\bsepsis\b",
            r"\bseptic\b",
            r"\bseptic\s+shock\b",
            r"\brigors\b",
            r"\bmottled\s+skin\b",
            r"\bpurpura\b",
            r"\bfebrile\s+neutropenia\b",
            r"\burosepsis\b",
            r"\bhigh\s+fever\b",
        ],
        "action": "Initiate Sepsis Six bundle: blood cultures, serum lactate, broad-spectrum IV antibiotics within 1 hour, 30 mL/kg crystalloid bolus, and urine output tracking.",
    },
    {
        "category": "respiratory_distress",
        "label": "Acute Respiratory Distress",
        "severity": "high",
        "weight": 1.05,
        "esi_cap": 2,
        "patterns": [
            r"\bshortness\s+of\s+breath\b",
            r"\bdyspnea\b",
            r"\bdyspnoea\b",
            r"\bcan'?t\s+breathe\b",
            r"\bbreathless\w*\b",
            r"\bcyanosis\b",
            r"\bhypoxi\w*\b",
            r"\basthma\s+attack\b",
            r"\bcopd\s+exacerbation\b",
            r"\brespiratory\s+distress\b",
            r"\baccessory\s+muscle\b",
            r"\bhemoptysis\b",
            r"\bwheez\w*\b",
        ],
        "action": "Assess airway patency & work of breathing, titrate supplemental O2 to target SpO2, prepare nebulized bronchodilators, and consider ABG/chest X-ray.",
    },
    {
        "category": "major_trauma",
        "label": "Major Trauma / Hemorrhage",
        "severity": "critical",
        "weight": 1.38,
        "esi_cap": 1,
        "patterns": [
            r"\buncontrolled\s+bleeding\b",
            r"\bactive\s+hemorrhage\b",
            r"\bactive\s+bleeding\b",
            r"\bgunshot\b",
            r"\bstab\s+wound\b",
            r"\bmajor\s+trauma\b",
            r"\broad\s+traffic\s+accident\b",
            r"\brta\b",
            r"\bpolytrauma\b",
            r"\bhead\s+injury\b",
            r"\bhematemesis\b",
            r"\bvomiting\s+blood\b",
            r"\bamputat\w*\b",
            r"\bsevere\s+burn\b",
        ],
        "action": "Apply primary ABCDE trauma survey, direct hemorrhage control, cervical spine precautions, two large-bore IV lines, and type & crossmatch blood.",
    },
    {
        "category": "neuro_emergency",
        "label": "Acute Neurological / Altered Mental State",
        "severity": "critical",
        "weight": 1.30,
        "esi_cap": 2,
        "patterns": [
            r"\bcardiac\s+arrest\b",
            r"\bunresponsive\b",
            r"\bcoma\b",
            r"\bactive\s+seizure\b",
            r"\bstatus\s+epilepticus\b",
            r"\bseizure\b",
            r"\bconvulsion\b",
            r"\bsyncope\b",
            r"\bpassed\s+out\b",
            r"\baltered\s+mental\b",
            r"\boverdose\b",
            r"\bpoisoning\b",
            r"\bacute\s+confusion\b",
        ],
        "action": "Check airway, capillary glucose, pupils, and GCS immediately; place in recovery position if indicated and prepare seizure/reversal protocol.",
    },
    {
        "category": "acute_abdomen",
        "label": "Acute Abdomen / GI Bleed",
        "severity": "high",
        "weight": 0.72,
        "esi_cap": 3,
        "patterns": [
            r"\bsevere\s+abdominal\b",
            r"\bacute\s+abdomen\b",
            r"\bperitonitis\b",
            r"\bgi\s+bleed\b",
            r"\bmelena\b",
            r"\bbloody\s+stool\b",
            r"\bappendicitis\b",
            r"\bectopic\b",
            r"\bflank\s+pain\b",
        ],
        "action": "Keep patient NPO, establish IV access, obtain CBC/lipase/renal panel, administer titrated analgesia, and evaluate need for ultrasound or CT abdomen.",
    },
    {
        "category": "moderate_complaint",
        "label": "Acute Moderate Complaint",
        "severity": "moderate",
        "weight": 0.28,
        "esi_cap": 4,
        "patterns": [
            r"\bfracture\b",
            r"\blaceration\b",
            r"\bfever\b",
            r"\bvomiting\b",
            r"\bdizziness\b",
            r"\bmigraine\b",
            r"\bcellulitis\b",
            r"\burinary\s+infection\b",
            r"\buti\b",
            r"\bback\s+pain\b",
            r"\bpalpitations\b",
        ],
        "action": "Perform focused physical examination, order targeted single/basic investigations as needed, and schedule clinician reassessment.",
    },
    {
        "category": "low_acuity",
        "label": "Low-Acuity / Primary Care Complaint",
        "severity": "low",
        "weight": -0.45,
        "esi_cap": 5,
        "patterns": [
            r"\bcommon\s+cold\b",
            r"\bupper\s+respiratory\s+infection\b",
            r"\buri\b",
            r"\bsore\s+throat\b",
            r"\brunny\s+nose\b",
            r"\bmild\s+cough\b",
            r"\bminor\s+cut\b",
            r"\bsprain\b",
            r"\bmild\s+rash\b",
            r"\bprescription\s+refill\b",
            r"\bmedication\s+refill\b",
            r"\btoothache\b",
            r"\bmild\s+headache\b",
            r"\broutine\s+check\b",
            r"\bsuture\s+removal\b",
        ],
        "action": "Fast-track or minor-injuries stream appropriate; provide symptomatic relief guidance, safety-net advice, and discharge follow-up plan.",
    },
]

# Pre-compile regex patterns for speed.
for _rule in _RED_FLAG_RULES:
    _rule["_compiled"] = [re.compile(p, re.IGNORECASE) for p in _rule["patterns"]]


# ---------------------------------------------------------------------------
# Sample Presets for Live Predictor Demo
# ---------------------------------------------------------------------------

SAMPLE_PRESETS: List[Dict[str, Any]] = [
    {
        "id": "septic_shock",
        "label": "Septic Shock Case",
        "tag": "ESI-1 / High Risk",
        "payload": {
            "full_name": "Demo — Ramesh Iyer",
            "age": 72,
            "sex": "M",
            "chief_complaint": "High fever with rigors, mottled skin, acute confusion, suspected septic shock",
            "comorbidities": ["diabetes", "ckd", "immunocompromised"],
            "pain_score": 6,
            "copd_scale2": False,
            "vitals": {
                "rr": 29,
                "spo2": 89,
                "supplemental_o2": True,
                "sbp": 82,
                "dbp": 48,
                "hr": 134,
                "temp_c": 39.6,
                "acvpu": "C",
            },
        },
    },
    {
        "id": "acute_mi",
        "label": "Acute MI Case",
        "tag": "ESI-2 / Emergent",
        "payload": {
            "full_name": "Demo — Anita Deshmukh",
            "age": 61,
            "sex": "F",
            "chief_complaint": "Crushing chest pain radiating to left arm with sweating and shortness of breath",
            "comorbidities": ["hypertension", "cad_hf", "diabetes"],
            "pain_score": 9,
            "copd_scale2": False,
            "vitals": {
                "rr": 23,
                "spo2": 93,
                "supplemental_o2": True,
                "sbp": 96,
                "dbp": 62,
                "hr": 116,
                "temp_c": 36.8,
                "acvpu": "A",
            },
        },
    },
    {
        "id": "acute_stroke",
        "label": "Acute Stroke FAST",
        "tag": "ESI-2 / Code Stroke",
        "payload": {
            "full_name": "Demo — Joseph Mathew",
            "age": 68,
            "sex": "M",
            "chief_complaint": "Sudden facial droop, slurred speech, and one-sided weakness (FAST positive)",
            "comorbidities": ["hypertension", "prior_stroke"],
            "pain_score": 2,
            "copd_scale2": False,
            "vitals": {
                "rr": 19,
                "spo2": 96,
                "supplemental_o2": False,
                "sbp": 194,
                "dbp": 106,
                "hr": 98,
                "temp_c": 36.9,
                "acvpu": "A",
            },
        },
    },
    {
        "id": "copd_scale2",
        "label": "COPD Exacerbation",
        "tag": "Scale 2 SpO2",
        "payload": {
            "full_name": "Demo — Harpreet Singh",
            "age": 74,
            "sex": "M",
            "chief_complaint": "COPD exacerbation with worsening dyspnea and audible wheeze, no chest pain",
            "comorbidities": ["copd_asthma", "hypertension"],
            "pain_score": 3,
            "copd_scale2": True,
            "vitals": {
                "rr": 25,
                "spo2": 90,
                "supplemental_o2": True,
                "sbp": 136,
                "dbp": 82,
                "hr": 108,
                "temp_c": 37.8,
                "acvpu": "A",
            },
        },
    },
    {
        "id": "stable_uri",
        "label": "Stable URI",
        "tag": "ESI-5 / Non-Urgent",
        "payload": {
            "full_name": "Demo — Meera Kulkarni",
            "age": 24,
            "sex": "F",
            "chief_complaint": "Mild cough, sore throat, and runny nose for 2 days, no chest pain, no shortness of breath",
            "comorbidities": [],
            "pain_score": 1,
            "copd_scale2": False,
            "vitals": {
                "rr": 15,
                "spo2": 99,
                "supplemental_o2": False,
                "sbp": 118,
                "dbp": 76,
                "hr": 74,
                "temp_c": 36.8,
                "acvpu": "A",
            },
        },
    },
]


# ---------------------------------------------------------------------------
# Helpers & Validation
# ---------------------------------------------------------------------------

def _clamp(val: float, low: float, high: float) -> float:
    return max(low, min(high, val))


def _sigmoid(z: float) -> float:
    """Numerically stable logistic sigmoid: 1 / (1 + exp(-z))."""
    if z >= 0:
        ez = math.exp(-z)
        return 1.0 / (1.0 + ez)
    ez = math.exp(z)
    return ez / (1.0 + ez)


def _to_float(value: Any, default: float, name: str, lo: float, hi: float) -> float:
    if value is None or value == "":
        return default
    try:
        num = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid numeric value for {name}: {value!r}") from exc
    if math.isnan(num) or math.isinf(num):
        raise ValueError(f"Invalid non-finite value for {name}: {value!r}")
    if num < lo or num > hi:
        raise ValueError(f"{name} must be between {lo} and {hi}, got {num}")
    return num


def _to_bool(value: Any, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    if isinstance(value, (int, float)):
        return bool(value)
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}


def normalize_vitals(vitals: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and normalize a vital-signs dictionary."""
    rr = int(round(_to_float(vitals.get("rr"), 16, "respiration_rate", 4, 70)))
    spo2 = int(round(_to_float(vitals.get("spo2"), 98, "spo2", 50, 100)))
    sbp = int(round(_to_float(vitals.get("sbp"), 120, "sbp", 40, 280)))
    dbp = int(round(_to_float(vitals.get("dbp"), 78, "dbp", 20, 180)))
    hr = int(round(_to_float(vitals.get("hr"), 76, "hr", 20, 250)))
    temp_c = round(_to_float(vitals.get("temp_c"), 36.8, "temp_c", 30.0, 44.0), 1)
    supplemental_o2 = _to_bool(vitals.get("supplemental_o2"), False)
    acvpu = str(vitals.get("acvpu", "A")).strip().upper()
    if acvpu not in {"A", "C", "V", "P", "U"}:
        raise ValueError(f"acvpu must be one of A, C, V, P, U; got {acvpu!r}")
    return {
        "rr": rr,
        "spo2": spo2,
        "supplemental_o2": supplemental_o2,
        "sbp": sbp,
        "dbp": dbp,
        "hr": hr,
        "temp_c": temp_c,
        "acvpu": acvpu,
    }


# ---------------------------------------------------------------------------
# 1. NEWS2 (National Early Warning Score 2)
# ---------------------------------------------------------------------------

def compute_news2(vitals: Dict[str, Any], copd_scale2: bool = False) -> Dict[str, Any]:
    """
    Compute the official Royal College of Physicians NEWS2 score (0–20).

    Parameters
    ----------
    vitals : dict with rr, spo2, supplemental_o2, sbp, hr, temp_c, acvpu
    copd_scale2 : bool — if True, use SpO2 Scale 2 (hypercapnic respiratory failure, target 88–92%)
    """
    v = normalize_vitals(vitals)
    rr = v["rr"]
    spo2 = v["spo2"]
    on_o2 = v["supplemental_o2"]
    sbp = v["sbp"]
    hr = v["hr"]
    temp = v["temp_c"]
    acvpu = v["acvpu"]

    # Respiration rate (breaths/min)
    if rr <= 8:
        rr_score = 3
    elif rr <= 11:
        rr_score = 1
    elif rr <= 20:
        rr_score = 0
    elif rr <= 24:
        rr_score = 2
    else:
        rr_score = 3

    # SpO2 Scale 1 vs Scale 2 (COPD / hypercapnic)
    if copd_scale2:
        if spo2 <= 83:
            spo2_score = 3
        elif spo2 <= 85:
            spo2_score = 2
        elif spo2 <= 87:
            spo2_score = 1
        elif spo2 <= 92:
            spo2_score = 0
        elif spo2 <= 94:
            spo2_score = 1 if on_o2 else 0
        elif spo2 <= 96:
            spo2_score = 2 if on_o2 else 0
        else:
            spo2_score = 3 if on_o2 else 0
    else:
        if spo2 <= 91:
            spo2_score = 3
        elif spo2 <= 93:
            spo2_score = 2
        elif spo2 <= 95:
            spo2_score = 1
        else:
            spo2_score = 0

    # Air or oxygen
    o2_score = 2 if on_o2 else 0

    # Systolic blood pressure (mmHg)
    if sbp <= 90:
        sbp_score = 3
    elif sbp <= 100:
        sbp_score = 2
    elif sbp <= 110:
        sbp_score = 1
    elif sbp <= 219:
        sbp_score = 0
    else:
        sbp_score = 3

    # Pulse / Heart rate (bpm)
    if hr <= 40:
        hr_score = 3
    elif hr <= 50:
        hr_score = 1
    elif hr <= 90:
        hr_score = 0
    elif hr <= 110:
        hr_score = 1
    elif hr <= 130:
        hr_score = 2
    else:
        hr_score = 3

    # Consciousness (ACVPU)
    acvpu_score = 0 if acvpu == "A" else 3

    # Temperature (°C)
    if temp <= 35.0:
        temp_score = 3
    elif temp <= 36.0:
        temp_score = 1
    elif temp <= 38.0:
        temp_score = 0
    elif temp <= 39.0:
        temp_score = 1
    else:
        temp_score = 2

    breakdown = {
        "rr": rr_score,
        "spo2": spo2_score,
        "supplemental_o2": o2_score,
        "sbp": sbp_score,
        "hr": hr_score,
        "acvpu": acvpu_score,
        "temp_c": temp_score,
    }
    total = sum(breakdown.values())
    single_red_score = any(
        score == 3 for key, score in breakdown.items() if key != "supplemental_o2"
    )
    max_single = max(breakdown.values())

    if total >= 7:
        risk_level = "High"
        monitoring = "Continuous monitoring; immediate emergency/critical care response"
        color = "#DC2626"
    elif total >= 5:
        risk_level = "Medium"
        monitoring = "Minimum hourly monitoring; urgent clinician review"
        color = "#EA580C"
    elif single_red_score:
        risk_level = "Low-Medium"
        monitoring = "Minimum hourly monitoring; urgent ward-level clinician review (single parameter = 3)"
        color = "#D97706"
    elif total >= 1:
        risk_level = "Low"
        monitoring = "Minimum 4–6 hourly monitoring; registered nurse assessment"
        color = "#0284C7"
    else:
        risk_level = "Low"
        monitoring = "Minimum 12 hourly routine observations"
        color = "#16A34A"

    return {
        "total": total,
        "max_score": 20,
        "scale_used": "Scale 2 (COPD/Hypercapnic)" if copd_scale2 else "Scale 1 (Standard)",
        "copd_scale2": bool(copd_scale2),
        "breakdown": breakdown,
        "single_red_score": single_red_score,
        "max_single": max_single,
        "risk_level": risk_level,
        "monitoring_frequency": monitoring,
        "color": color,
        "normalized_vitals": v,
    }


# ---------------------------------------------------------------------------
# 2. Chief-Complaint Red-Flag NLP Matcher (Negation-Aware)
# ---------------------------------------------------------------------------

def _is_negated(text: str, match_start: int) -> bool:
    """Inspect up to 4 preceding tokens (same clause) for negation cues."""
    prefix = text[:match_start]
    # Split by clause boundaries so "no cough. Severe chest pain" won't negate chest pain.
    clause = re.split(r"[.;:!?]|\bbut\b|\bhowever\b", prefix)[-1]
    tokens = re.findall(r"[a-z']+", clause.lower())[-4:]
    return any(tok in _NEGATION_TOKENS for tok in tokens)


def analyze_chief_complaint(text: str) -> Dict[str, Any]:
    """
    Match chief complaint against clinical red-flag rules with clause-aware negation detection.
    """
    raw = (text or "").strip()
    lower = raw.lower()
    matched: List[Dict[str, Any]] = []
    negated: List[Dict[str, Any]] = []

    for rule in _RED_FLAG_RULES:
        found_positive: Optional[str] = None
        found_negative: Optional[str] = None
        for pattern in rule["_compiled"]:
            for m in pattern.finditer(lower):
                phrase = m.group(0)
                if _is_negated(lower, m.start()):
                    if found_negative is None:
                        found_negative = phrase
                else:
                    found_positive = phrase
                    break
            if found_positive is not None:
                break

        if found_positive is not None:
            matched.append({
                "category": rule["category"],
                "label": rule["label"],
                "severity": rule["severity"],
                "weight": rule["weight"],
                "esi_cap": rule["esi_cap"],
                "matched_term": found_positive,
                "action": rule["action"],
            })
        elif found_negative is not None:
            negated.append({
                "category": rule["category"],
                "label": rule["label"],
                "matched_term": found_negative,
            })

    # If a high/critical flag matched, suppress low_acuity negative weight distortion.
    has_high_or_crit = any(f["severity"] in {"critical", "high"} for f in matched)
    if has_high_or_crit:
        matched = [f for f in matched if f["category"] != "low_acuity"]

    matched.sort(key=lambda x: (-x["weight"], x["esi_cap"]))

    total_weight = sum(f["weight"] for f in matched)
    # Cap stacked complaint contribution to avoid unrealistic extreme logits
    capped_weight = _clamp(total_weight, -0.60, 2.40)

    return {
        "raw_text": raw,
        "flags": matched,
        "negated_flags": negated,
        "has_critical_flag": any(f["severity"] == "critical" for f in matched),
        "has_high_flag": any(f["severity"] == "high" for f in matched),
        "has_low_acuity_only": bool(matched) and all(f["severity"] == "low" for f in matched),
        "min_esi_cap": min((f["esi_cap"] for f in matched), default=5),
        "total_weight": round(total_weight, 3),
        "capped_weight": round(capped_weight, 3),
    }


# ---------------------------------------------------------------------------
# 3. Complete Triage & XAI Assessment Engine
# ---------------------------------------------------------------------------

def _comorbidity_contribution(comorbidities: List[str]) -> Tuple[float, List[str]]:
    valid_labels: List[str] = []
    raw_sum = 0.0
    seen = set()
    for code in comorbidities or []:
        key = str(code).strip().lower()
        if key in seen:
            continue
        seen.add(key)
        if key in COMORBIDITY_OPTIONS:
            label, weight = COMORBIDITY_OPTIONS[key]
            valid_labels.append(label)
            raw_sum += weight
    # Gentle diminishing returns when many comorbidities stack.
    return round(min(raw_sum, 1.35), 3), valid_labels


def _age_contribution(age: int) -> Tuple[float, str]:
    if age < 2:
        return 0.65, "Infant / High physiological vulnerability (<2 yrs)"
    if age < 12:
        return 0.25, "Pediatric patient (2–11 yrs)"
    if age < 45:
        return -0.25, "Young adult baseline (12–44 yrs)"
    if age < 65:
        return 0.15, "Middle-aged risk factor (45–64 yrs)"
    if age < 75:
        return 0.42, "Older adult vulnerability (65–74 yrs)"
    if age < 85:
        return 0.68, "Elderly high risk (75–84 yrs)"
    return 0.92, "Very elderly frailty risk (≥85 yrs)"


def _classify_esi(
    news2: Dict[str, Any],
    nlp: Dict[str, Any],
    age: int,
    pain_score: int,
    comorbidity_count: int,
    deterioration_prob: float,
) -> Tuple[int, str]:
    """
    Hybrid rule-based + risk-calibrated ESI Level 1–5 classifier.
    Returns (esi_level, decision_rule_path).
    """
    v = news2["normalized_vitals"]
    total = news2["total"]
    acvpu = v["acvpu"]
    spo2 = v["spo2"]
    sbp = v["sbp"]
    hr = v["hr"]
    rr = v["rr"]
    categories = {f["category"] for f in nlp["flags"]}

    # ESI-1: Immediate life-threatening compromise
    if acvpu in {"P", "U"}:
        return 1, f"ACVPU = {acvpu} (severely depressed consciousness requiring immediate resuscitation)"
    if sbp <= 75 or (sbp <= 85 and (total >= 7 or "sepsis" in categories or "major_trauma" in categories)):
        return 1, f"Severe hypotension / shock (SBP {sbp} mmHg, NEWS2 {total})"
    if rr <= 8 or (rr >= 32 and spo2 <= 88):
        return 1, f"Impending respiratory arrest (RR {rr}/min, SpO2 {spo2}%)"
    if spo2 <= 84 and not news2["copd_scale2"]:
        return 1, f"Critical hypoxemia (SpO2 {spo2}% on Scale 1)"
    if spo2 <= 80 and news2["copd_scale2"]:
        return 1, f"Critical hypoxemia (SpO2 {spo2}% on Scale 2)"
    if hr <= 35 or hr >= 160:
        return 1, f"Extreme arrhythmia/hemodynamic risk (HR {hr} bpm)"
    if "anaphylaxis" in categories and (total >= 4 or spo2 <= 93 or sbp <= 100):
        return 1, "Anaphylaxis/airway compromise with physiological instability"
    if "major_trauma" in categories and (total >= 6 or sbp <= 95):
        return 1, "Major trauma/active hemorrhage with hemodynamic compromise"
    if total >= 11 or (total >= 9 and deterioration_prob >= 0.85):
        return 1, f"Critical composite NEWS2 ({total}) & deterioration probability ({deterioration_prob*100:.1f}%)"

    # ESI-2: High-risk situation, acute confusion, severe pain/distress, or NEWS2 >= 7
    if total >= 7:
        return 2, f"NEWS2 ≥ 7 high clinical risk (score {total})"
    if acvpu in {"C", "V"}:
        return 2, f"New acute confusion / altered responsiveness (ACVPU = {acvpu})"
    if nlp["has_critical_flag"]:
        crit = next(f["label"] for f in nlp["flags"] if f["severity"] == "critical")
        return 2, f"High-risk red-flag presentation: {crit}"
    if pain_score >= 8 and (total >= 2 or comorbidity_count >= 1 or nlp["has_high_flag"]):
        return 2, f"Severe pain/distress ({pain_score}/10) with clinical risk context"
    if news2["single_red_score"] and (nlp["has_high_flag"] or age >= 65 or comorbidity_count >= 2):
        return 2, f"Single NEWS2 extreme parameter (=3) with compounding risk factors"
    if deterioration_prob >= 0.55:
        return 2, f"Model deterioration probability ≥ 55% ({deterioration_prob*100:.1f}%)"

    # ESI-3: Urgent — moderate physiological warning or multiple resources expected
    if total >= 5:
        return 3, f"NEWS2 5–6 medium clinical risk (score {total})"
    if news2["single_red_score"]:
        return 3, f"Single NEWS2 extreme parameter (=3) requiring urgent review (NEWS2 {total})"
    if nlp["has_high_flag"]:
        high_lbl = next(f["label"] for f in nlp["flags"] if f["severity"] == "high")
        return 3, f"High-resource acute complaint: {high_lbl}"
    if pain_score >= 7:
        return 3, f"Significant pain ({pain_score}/10) requiring analgesia & workup"
    if total >= 3 or (total >= 2 and (age >= 65 or comorbidity_count >= 2)):
        return 3, f"Moderate physiological deviation (NEWS2 {total}) with multi-resource likelihood"
    if "acute_abdomen" in categories or deterioration_prob >= 0.25:
        return 3, f"Multi-resource diagnostic need (deterioration risk {deterioration_prob*100:.1f}%)"

    # ESI-4: Less Urgent — single simple resource likely
    if total >= 1 or (pain_score >= 4) or any(f["category"] == "moderate_complaint" for f in nlp["flags"]):
        return 4, f"Mild physiological change or single-resource complaint (NEWS2 {total}, pain {pain_score}/10)"
    if age >= 70 or comorbidity_count >= 2:
        return 4, "Stable vitals but age/comorbidity profile warrants basic evaluation"

    # ESI-5: Non-Urgent — stable, no resources required
    return 5, "Normal NEWS2 (0), alert, no red flags, low deterioration risk"


def _build_actions(
    esi_level: int,
    news2: Dict[str, Any],
    nlp: Dict[str, Any],
    pain_score: int,
) -> List[str]:
    actions: List[str] = []
    if esi_level == 1:
        actions.append("Move immediately to Resuscitation Bay; notify ED Attending & Crash Team now.")
        actions.append("Initiate continuous ECG, NIBP (q3–5 min), pulse oximetry, and dual large-bore IV access.")
    elif esi_level == 2:
        actions.append("Place in High-Acuity Monitored Bed (< 10 min physician review).")
        actions.append("Continuous telemetry & SpO2 monitoring; repeat vitals every 10–15 minutes.")
    elif esi_level == 3:
        actions.append("Assign to Acute Care / Urgent Zone; repeat NEWS2 every 30–60 minutes.")
    elif esi_level == 4:
        actions.append("Route to Standard Urgent/Fast-Track Zone; target clinician assessment within 60 minutes.")
    else:
        actions.append("Direct to Non-Urgent / Minor Stream; provide discharge safety-netting if stable.")

    if news2["normalized_vitals"]["supplemental_o2"] and news2["breakdown"]["spo2"] >= 2:
        target = "88–92% (Scale 2 COPD)" if news2["copd_scale2"] else "94–98% (Scale 1)"
        actions.append(f"Escalate/titrate oxygen therapy to target SpO2 {target}; consider ABG.")
    if news2["breakdown"]["sbp"] == 3 and news2["normalized_vitals"]["sbp"] <= 90:
        actions.append("Check bilateral BP, capillary refill, serum lactate; prepare IV crystalloid challenge.")
    if news2["normalized_vitals"]["acvpu"] != "A":
        actions.append("Immediate bedside blood glucose check and full GCS neurological reassessment.")

    for flag in nlp["flags"][:3]:
        act = flag["action"]
        if act not in actions:
            actions.append(act)

    if pain_score >= 7:
        actions.append(f"Administer timely protocol-guided analgesia and reassess pain score ({pain_score}/10) in 20 min.")

    return actions[:6]


def _build_justification(
    esi_level: int,
    rule_path: str,
    news2: Dict[str, Any],
    nlp: Dict[str, Any],
    deterioration_prob: float,
    top_drivers: List[Dict[str, Any]],
) -> str:
    meta = ESI_META[esi_level]
    pct = deterioration_prob * 100.0
    driver_phrases = [
        f"{d['feature']} ({d['value_label']}, {d['contribution']:+.2f})"
        for d in top_drivers[:3]
        if d["contribution"] > 0.05
    ]
    base = (
        f"Assigned {meta['short']} ({meta['label']}, target {meta['target_time']}). "
        f"Primary trigger: {rule_path}. "
        f"NEWS2 is {news2['total']}/20 ({news2['risk_level']} risk, {news2['scale_used']}) "
        f"with an estimated 24-hour clinical deterioration probability of {pct:.1f}%."
    )
    if driver_phrases:
        base += f" Top risk drivers: {', '.join(driver_phrases)}."
    if nlp["negated_flags"]:
        neg_names = ", ".join(f["matched_term"] for f in nlp["negated_flags"][:2])
        base += f" Negated symptoms excluded from risk score: {neg_names}."
    return base


def assess_patient(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Run full NeuroTriage AI clinical pipeline:
      1. Validate vitals & demographics
      2. Compute NEWS2 (Scale 1 or COPD Scale 2)
      3. Run negation-aware chief-complaint red-flag NLP
      4. Compute additive XAI log-odds attributions & logistic deterioration probability
      5. Classify ESI Level 1–5
      6. Generate clinical justification & prioritized immediate actions
    """
    age = int(round(_to_float(payload.get("age"), 40, "age", 0, 120)))
    sex = str(payload.get("sex", "U")).strip().upper()[:1] or "U"
    pain_score = int(round(_to_float(payload.get("pain_score"), 0, "pain_score", 0, 10)))
    copd_scale2 = _to_bool(payload.get("copd_scale2"), False)
    chief_complaint = str(payload.get("chief_complaint", "")).strip()

    comorb_raw = payload.get("comorbidities", [])
    if isinstance(comorb_raw, str):
        comorb_list = [c.strip() for c in comorb_raw.split(",") if c.strip()]
    elif isinstance(comorb_raw, list):
        comorb_list = [str(c).strip() for c in comorb_raw if str(c).strip()]
    else:
        comorb_list = []

    vitals_in = payload.get("vitals") if isinstance(payload.get("vitals"), dict) else payload
    news2 = compute_news2(vitals_in, copd_scale2=copd_scale2)
    v = news2["normalized_vitals"]
    nlp = analyze_chief_complaint(chief_complaint)

    # ---- Additive XAI Log-Odds Model (Transparent Logistic Attribution) ----
    # Baseline intercept corresponds to ~6.6% baseline 24h deterioration rate in ED cohort.
    base_logit = -2.65
    base_prob = _sigmoid(base_logit)

    attributions: List[Dict[str, Any]] = []

    def add_attr(key: str, feature: str, value_label: str, contribution: float, group: str) -> None:
        attributions.append({
            "key": key,
            "feature": feature,
            "value_label": value_label,
            "contribution": round(contribution, 3),
            "direction": "risk" if contribution > 0.001 else ("protective" if contribution < -0.001 else "neutral"),
            "group": group,
        })

    #NEWS2 vital sub-scores mapped to calibrated log-odds weights
    b = news2["breakdown"]
    add_attr("rr", "Respiration Rate", f"{v['rr']} /min (NEWS2 +{b['rr']})", b["rr"] * 0.48 - (0.08 if b["rr"] == 0 else 0.0), "vitals")
    add_attr("spo2", "SpO2 Oxygenation", f"{v['spo2']}% ({'Scale 2' if copd_scale2 else 'Scale 1'}, +{b['spo2']})", b["spo2"] * 0.56 - (0.08 if b["spo2"] == 0 else 0.0), "vitals")
    add_attr("supplemental_o2", "Supplemental Oxygen", "On O2 (+2)" if v["supplemental_o2"] else "Room Air (+0)", 0.52 if v["supplemental_o2"] else -0.05, "vitals")
    add_attr("sbp", "Systolic BP", f"{v['sbp']}/{v['dbp']} mmHg (NEWS2 +{b['sbp']})", b["sbp"] * 0.54 - (0.08 if b["sbp"] == 0 else 0.0), "vitals")
    add_attr("hr", "Heart Rate", f"{v['hr']} bpm (NEWS2 +{b['hr']})", b["hr"] * 0.42 - (0.06 if b["hr"] == 0 else 0.0), "vitals")
    add_attr("temp_c", "Temperature", f"{v['temp_c']:.1f} °C (NEWS2 +{b['temp_c']})", b["temp_c"] * 0.34 - (0.04 if b["temp_c"] == 0 else 0.0), "vitals")
    add_attr("acvpu", "Consciousness (ACVPU)", f"{v['acvpu']} (NEWS2 +{b['acvpu']})", 1.25 if v["acvpu"] in {"P", "U"} else (0.95 if v["acvpu"] in {"C", "V"} else -0.10), "vitals")

    if news2["single_red_score"]:
        add_attr("extreme_param", "Single Extreme Vital (=3)", "NEWS2 Red Flag", 0.38, "vitals")

    # Red-flag NLP contribution
    if nlp["flags"]:
        top_labels = ", ".join(f["label"] for f in nlp["flags"][:2])
        add_attr("nlp_flags", "Chief-Complaint NLP", top_labels, nlp["capped_weight"], "complaint")
    else:
        add_attr("nlp_flags", "Chief-Complaint NLP", "No red flags detected", -0.12, "complaint")

    # Age risk
    age_w, age_lbl = _age_contribution(age)
    add_attr("age", "Patient Age", f"{age} yrs — {age_lbl}", age_w, "demographics")

    # Comorbidities
    comorb_w, comorb_labels = _comorbidity_contribution(comorb_list)
    if comorb_labels:
        add_attr("comorbidities", "Comorbidities", f"{len(comorb_labels)} ({', '.join(comorb_labels[:3])})", comorb_w, "history")
    else:
        add_attr("comorbidities", "Comorbidities", "None reported", -0.15, "history")

    # Pain severity
    if pain_score >= 8:
        pain_w = 0.38
    elif pain_score >= 5:
        pain_w = 0.16
    elif pain_score >= 1:
        pain_w = 0.04
    else:
        pain_w = -0.04
    add_attr("pain", "Pain Score", f"{pain_score}/10", pain_w, "complaint")

    # Sort attributions by absolute magnitude for waterfall & explanation clarity
    attributions_sorted = sorted(attributions, key=lambda x: abs(x["contribution"]), reverse=True)

    # Compute exact cumulative linear predictor (z) & running probability
    running_z = base_logit
    for item in attributions_sorted:
        item["start_z"] = round(running_z, 3)
        running_z += item["contribution"]
        item["end_z"] = round(running_z, 3)
        item["running_prob_pct"] = round(_sigmoid(running_z) * 100.0, 1)

    linear_z = round(running_z, 4)
    deterioration_prob = _clamp(_sigmoid(linear_z), 0.005, 0.995)
    # Also compute exponential cumulative hazard transform for comparison: 1 - exp(-exp(z_haz))
    # Scaled so z_haz = z - 0.85 maps clinical risk smoothly into [0, 1)
    hazard_rate = math.exp(_clamp(linear_z - 0.85, -8.0, 2.5))
    hazard_transform_prob = round(_clamp(1.0 - math.exp(-hazard_rate), 0.005, 0.995), 4)

    esi_level, rule_path = _classify_esi(
        news2=news2,
        nlp=nlp,
        age=age,
        pain_score=pain_score,
        comorbidity_count=len(comorb_labels),
        deterioration_prob=deterioration_prob,
    )
    esi_info = ESI_META[esi_level]

    if deterioration_prob >= 0.70:
        risk_band = "Critical"
    elif deterioration_prob >= 0.45:
        risk_band = "High"
    elif deterioration_prob >= 0.20:
        risk_band = "Moderate"
    else:
        risk_band = "Low"

    actions = _build_actions(esi_level, news2, nlp, pain_score)
    justification = _build_justification(
        esi_level=esi_level,
        rule_path=rule_path,
        news2=news2,
        nlp=nlp,
        deterioration_prob=deterioration_prob,
        top_drivers=attributions_sorted,
    )

    return {
        "esi_level": esi_level,
        "esi_label": esi_info["label"],
        "esi_short": esi_info["short"],
        "esi_color": esi_info["color"],
        "esi_bg": esi_info["bg"],
        "target_time": esi_info["target_time"],
        "rule_path": rule_path,
        "news2": news2,
        "nlp": nlp,
        "demographics": {
            "age": age,
            "sex": sex,
            "pain_score": pain_score,
            "comorbidities": comorb_list,
            "comorbidity_labels": comorb_labels,
            "copd_scale2": copd_scale2,
        },
        "deterioration": {
            "probability": round(deterioration_prob, 4),
            "percent": round(deterioration_prob * 100.0, 1),
            "hazard_transform_percent": round(hazard_transform_prob * 100.0, 1),
            "risk_band": risk_band,
            "base_logit": round(base_logit, 3),
            "base_rate_percent": round(base_prob * 100.0, 1),
            "linear_z": linear_z,
            "formula": "p = 1 / (1 + exp(-z)) where z = b0 + sum(phi_i)",
        },
        "xai": {
            "base_logit": round(base_logit, 3),
            "final_logit": linear_z,
            "base_rate_percent": round(base_prob * 100.0, 1),
            "final_percent": round(deterioration_prob * 100.0, 1),
            "attributions": attributions_sorted,
            "top_positive_drivers": [a for a in attributions_sorted if a["contribution"] > 0][:5],
            "top_protective_drivers": [a for a in attributions_sorted if a["contribution"] < 0][:3],
        },
        "clinical_justification": justification,
        "recommended_actions": actions,
    }


# ---------------------------------------------------------------------------
# 4. Cohort Validation & Confusion Metrics
# ---------------------------------------------------------------------------

def compute_validation_metrics(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Evaluate predicted ESI levels against clinician-labeled ground_truth_esi.
    Each record must contain integer 'ground_truth_esi' and 'predicted_esi' in 1..5.
    """
    matrix = [[0 for _ in range(5)] for _ in range(5)]
    valid: List[Tuple[int, int]] = []
    for r in records:
        gt = r.get("ground_truth_esi")
        pred = r.get("predicted_esi")
        if gt in {1, 2, 3, 4, 5} and pred in {1, 2, 3, 4, 5}:
            valid.append((int(gt), int(pred)))
            matrix[int(gt) - 1][int(pred) - 1] += 1

    n = len(valid)
    if n == 0:
        return {
            "sample_count": 0,
            "confusion_matrix": matrix,
            "exact_accuracy": 0.0,
            "within_one_accuracy": 0.0,
            "under_triage_count": 0,
            "over_triage_count": 0,
            "under_triage_rate": 0.0,
            "over_triage_rate": 0.0,
            "weighted_kappa": 0.0,
            "binary_high_acuity": {
                "definition": "High-Acuity (ESI 1–2) vs Lower-Acuity (ESI 3–5)",
                "tp": 0, "tn": 0, "fp": 0, "fn": 0,
                "accuracy": 0.0, "sensitivity": 0.0, "specificity": 0.0,
                "precision": 0.0, "npv": 0.0, "f1": 0.0,
            },
            "per_class": [],
            "macro_f1": 0.0,
        }

    exact = sum(1 for gt, pred in valid if gt == pred)
    within_one = sum(1 for gt, pred in valid if abs(gt - pred) <= 1)
    # Under-triage: predicted level number > ground truth (assigned less urgent than reality)
    under_triage = sum(1 for gt, pred in valid if pred > gt)
    # Over-triage: predicted level number < ground truth (assigned more urgent than reality)
    over_triage = sum(1 for gt, pred in valid if pred < gt)

    # Binary high-acuity evaluation: Positive = ESI 1 or 2
    tp = sum(1 for gt, pred in valid if gt <= 2 and pred <= 2)
    tn = sum(1 for gt, pred in valid if gt >= 3 and pred >= 3)
    fp = sum(1 for gt, pred in valid if gt >= 3 and pred <= 2)
    fn = sum(1 for gt, pred in valid if gt <= 2 and pred >= 3)

    bin_acc = (tp + tn) / n
    sensitivity = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    specificity = tn / (tn + fp) if (tn + fp) > 0 else 0.0
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    npv = tn / (tn + fn) if (tn + fn) > 0 else 0.0
    f1 = (2 * precision * sensitivity / (precision + sensitivity)) if (precision + sensitivity) > 0 else 0.0

    # Per-class precision, recall, F1
    per_class: List[Dict[str, Any]] = []
    f1_sum = 0.0
    active_classes = 0
    for idx in range(5):
        lvl = idx + 1
        c_tp = matrix[idx][idx]
        c_fn = sum(matrix[idx][j] for j in range(5)) - c_tp
        c_fp = sum(matrix[i][idx] for i in range(5)) - c_tp
        support = c_tp + c_fn
        c_prec = c_tp / (c_tp + c_fp) if (c_tp + c_fp) > 0 else 0.0
        c_rec = c_tp / (c_tp + c_fn) if (c_tp + c_fn) > 0 else 0.0
        c_f1 = (2 * c_prec * c_rec / (c_prec + c_rec)) if (c_prec + c_rec) > 0 else 0.0
        if support > 0:
            f1_sum += c_f1
            active_classes += 1
        per_class.append({
            "esi_level": lvl,
            "label": ESI_META[lvl]["label"],
            "color": ESI_META[lvl]["color"],
            "support": support,
            "predicted_count": c_tp + c_fp,
            "precision": round(c_prec, 4),
            "recall": round(c_rec, 4),
            "f1": round(c_f1, 4),
        })

    macro_f1 = f1_sum / active_classes if active_classes > 0 else 0.0

    # Quadratic weighted Cohen's Kappa (standard triage inter-rater agreement metric)
    gt_hist = [sum(matrix[i][j] for j in range(5)) for i in range(5)]
    pred_hist = [sum(matrix[i][j] for i in range(5)) for j in range(5)]
    num = 0.0
    den = 0.0
    for i in range(5):
        for j in range(5):
            w = ((i - j) ** 2) / 16.0  # (5 - 1)^2 = 16
            expected = (gt_hist[i] * pred_hist[j]) / n
            num += w * matrix[i][j]
            den += w * expected
    kappa = (1.0 - num / den) if den > 0 else (1.0 if num == 0 else 0.0)

    return {
        "sample_count": n,
        "confusion_matrix": matrix,
        "exact_accuracy": round(exact / n, 4),
        "within_one_accuracy": round(within_one / n, 4),
        "under_triage_count": under_triage,
        "over_triage_count": over_triage,
        "under_triage_rate": round(under_triage / n, 4),
        "over_triage_rate": round(over_triage / n, 4),
        "weighted_kappa": round(kappa, 4),
        "binary_high_acuity": {
            "definition": "High-Acuity (ESI 1–2) vs Lower-Acuity (ESI 3–5)",
            "tp": tp,
            "tn": tn,
            "fp": fp,
            "fn": fn,
            "accuracy": round(bin_acc, 4),
            "sensitivity": round(sensitivity, 4),
            "specificity": round(specificity, 4),
            "precision": round(precision, 4),
            "npv": round(npv, 4),
            "f1": round(f1, 4),
        },
        "per_class": per_class,
        "macro_f1": round(macro_f1, 4),
    }
