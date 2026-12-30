"""MedChain RxGuard — Drug-Drug Interaction Graph, Allergy & Dosage Safety Engine."""
from __future__ import annotations
from typing import Any

DRUG_CLASSES = {
    "warfarin": "anticoagulant", "aspirin": "nsaid", "ibuprofen": "nsaid", "naproxen": "nsaid",
    "diclofenac": "nsaid", "clopidogrel": "antiplatelet", "heparin": "anticoagulant",
    "metformin": "biguanide", "glimepiride": "sulfonylurea", "insulin": "insulin",
    "lisinopril": "ace_inhibitor", "losartan": "arb", "spironolactone": "k_sparing_diuretic",
    "atorvastatin": "statin", "simvastatin": "statin", "clarithromycin": "macrolide",
    "amoxicillin": "penicillin", "azithromycin": "macrolide", "ciprofloxacin": "fluoroquinolone",
    "sertraline": "ssri", "fluoxetine": "ssri", "tramadol": "opioid", "alprazolam": "benzodiazepine",
    "paracetamol": "analgesic", "omeprazole": "ppi", "pantoprazole": "ppi",
}

INTERACTIONS = [
    ("warfarin", "aspirin", "MAJOR", "Severe GI & systemic bleeding risk (additive antiplatelet + anticoagulant)."),
    ("warfarin", "ibuprofen", "MAJOR", "Increased bleeding risk and elevated INR; prefer paracetamol."),
    ("warfarin", "clarithromycin", "MAJOR", "CYP3A4/2C9 inhibition raises warfarin concentration sharply."),
    ("aspirin", "ibuprofen", "MODERATE", "Ibuprofen blocks aspirin's antiplatelet COX-1 site; GI ulcer risk."),
    ("clopidogrel", "omeprazole", "MAJOR", "CYP2C19 inhibition reduces clopidogrel activation; switch to pantoprazole."),
    ("lisinopril", "spironolactone", "MAJOR", "High risk of dangerous hyperkalemia; monitor serum K+."),
    ("lisinopril", "ibuprofen", "MODERATE", "NSAID attenuates ACEi effect and increases renal injury risk."),
    ("simvastatin", "clarithromycin", "CONTRAINDICATED", "Severe myopathy & rhabdomyolysis risk via CYP3A4 blockade."),
    ("sertraline", "tramadol", "MAJOR", "Risk of serotonin syndrome and lowered seizure threshold."),
    ("tramadol", "alprazolam", "MAJOR", "CNS & respiratory depression; avoid concurrent sedative-opioid use."),
    ("fluoxetine", "tramadol", "MAJOR", "Serotonin toxicity and reduced tramadol analgesia (CYP2D6)."),
    ("ciprofloxacin", "glimepiride", "MODERATE", "Risk of severe hypoglycemia or dysglycemia."),
    ("metformin", "ciprofloxacin", "MINOR", "Monitor blood glucose fluctuations during antibiotic therapy."),
    ("warfarin", "paracetamol", "MINOR", "Safe in low doses; monitor INR if >2g/day for >3 days."),
]

ALLERGY_CROSS = {
    "penicillin": ["amoxicillin"],
    "nsaid": ["aspirin", "ibuprofen", "naproxen", "diclofenac"],
    "sulfa": ["glimepiride"],
}

def check_prescription(drugs: list[str], allergies: list[str] | None = None, age: int = 45, egfr: float = 85.0) -> dict[str, Any]:
    clean = list(dict.fromkeys(d.strip().lower() for d in drugs if d.strip()))
    algs = [a.strip().lower() for a in (allergies or []) if a.strip()]
    alerts = []
    edges = []
    for i in range(len(clean)):
        for j in range(i + 1, len(clean)):
            a, b = clean[i], clean[j]
            match = next((x for x in INTERACTIONS if {x[0], x[1]} == {a, b}), None)
            if match:
                sev, msg = match[2], match[3]
                alerts.append({"type": "DDI", "severity": sev, "pair": [a, b], "message": msg})
                edges.append({"source": a, "target": b, "severity": sev})
    for a in algs:
        hit_drugs = [d for d in clean if d == a or d in ALLERGY_CROSS.get(a, []) or DRUG_CLASSES.get(d) == a]
        for h in hit_drugs:
            alerts.append({"type": "ALLERGY", "severity": "CONTRAINDICATED", "pair": [h], "message": f"Patient allergy conflict ({a}) with {h}."})
    if egfr < 30 and "metformin" in clean:
        alerts.append({"type": "RENAL", "severity": "CONTRAINDICATED", "pair": ["metformin"], "message": f"eGFR {egfr} < 30 mL/min: metformin lactic acidosis risk."})
    if age >= 65 and any(d in clean for d in ("alprazolam", "tramadol", "diclofenac")):
        alerts.append({"type": "GERIATRIC", "severity": "MODERATE", "pair": ["age>=65"], "message": "Beers Criteria caution: avoid sedatives/strong NSAIDs in older adults."})
    weights = {"CONTRAINDICATED": 45, "MAJOR": 28, "MODERATE": 14, "MINOR": 5}
    penalty = min(100, sum(weights.get(a["severity"], 5) for a in alerts))
    safety_score = max(0, 100 - penalty)
    status = "UNSAFE" if any(a["severity"] == "CONTRAINDICATED" for a in alerts) else "HIGH_RISK" if any(a["severity"] == "MAJOR" for a in alerts) else "CAUTION" if alerts else "SAFE"
    return {
        "drugs": [{"name": d, "class": DRUG_CLASSES.get(d, "other")} for d in clean],
        "edges": edges, "alerts": alerts, "safety_score": safety_score, "status": status,
        "alert_count": len(alerts),
    }
