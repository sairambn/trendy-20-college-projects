"""
SQLite persistence layer for NeuroTriage AI.

Stores patients, longitudinal vitals history, and clinician override audit logs.
Auto-creates schema and seeds 12 realistic diverse patient cases across ESI 1–5.
"""

from __future__ import annotations

import csv
import io
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from app.engine import (
    ESI_META,
    assess_patient,
    compute_validation_metrics,
    normalize_vitals,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "neurotriage.db"

VALID_STATUSES = {"Waiting", "In Assessment", "Treatment", "Admitted", "Discharged"}


def _utc_iso(dt: Optional[datetime] = None) -> str:
    return (dt or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")


@contextmanager
def _connect(db_path: Path) -> Iterator[sqlite3.Connection]:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    try:
        yield conn
    finally:
        conn.close()


def _csv_safe(value: Any) -> str:
    """Prevent spreadsheet formula injection in exported CSV cells."""
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text


def _zone_for_esi(esi_level: int) -> str:
    return {
        1: "Resuscitation Bay 1",
        2: "High-Acuity Monitored Zone",
        3: "Acute Care Pod B",
        4: "Fast-Track Clinic",
        5: "Minor Stream / OPD",
    }.get(esi_level, "Triage Waiting Area")


def _seed_patients_data() -> List[Dict[str, Any]]:
    """12 realistic, diverse patient cases spanning ESI 1–5 with vitals history trends."""
    return [
        {
            "mrn": "NT-2026-1001",
            "full_name": "Arjun Subramanian",
            "age": 72,
            "sex": "M",
            "chief_complaint": "High fever with rigors, mottled skin, acute confusion, suspected septic shock",
            "comorbidities": ["diabetes", "ckd", "immunocompromised"],
            "pain_score": 6,
            "copd_scale2": False,
            "ground_truth_esi": 1,
            "status": "Treatment",
            "assigned_zone": "Resuscitation Bay 1",
            "minutes_ago": 42,
            "history": [
                {"rr": 24, "spo2": 93, "supplemental_o2": False, "sbp": 96, "dbp": 58, "hr": 118, "temp_c": 38.9, "acvpu": "A", "offset": 42},
                {"rr": 27, "spo2": 91, "supplemental_o2": True, "sbp": 88, "dbp": 52, "hr": 126, "temp_c": 39.3, "acvpu": "C", "offset": 28},
                {"rr": 29, "spo2": 89, "supplemental_o2": True, "sbp": 82, "dbp": 48, "hr": 134, "temp_c": 39.6, "acvpu": "C", "offset": 14},
                {"rr": 30, "spo2": 88, "supplemental_o2": True, "sbp": 78, "dbp": 46, "hr": 139, "temp_c": 39.5, "acvpu": "P", "offset": 3},
            ],
        },
        {
            "mrn": "NT-2026-1002",
            "full_name": "Kavita Nair",
            "age": 34,
            "sex": "F",
            "chief_complaint": "Severe allergic reaction with throat swelling, stridor, and anaphylaxis after peanut ingestion",
            "comorbidities": ["copd_asthma"],
            "pain_score": 5,
            "copd_scale2": False,
            "ground_truth_esi": 1,
            "status": "Treatment",
            "assigned_zone": "Resuscitation Bay 2",
            "minutes_ago": 26,
            "history": [
                {"rr": 26, "spo2": 90, "supplemental_o2": False, "sbp": 86, "dbp": 52, "hr": 132, "temp_c": 36.9, "acvpu": "A", "offset": 26},
                {"rr": 28, "spo2": 88, "supplemental_o2": True, "sbp": 80, "dbp": 48, "hr": 138, "temp_c": 36.8, "acvpu": "V", "offset": 15},
                {"rr": 22, "spo2": 93, "supplemental_o2": True, "sbp": 94, "dbp": 58, "hr": 122, "temp_c": 36.8, "acvpu": "A", "offset": 4},
            ],
        },
        {
            "mrn": "NT-2026-1003",
            "full_name": "Rajeshwar Rao",
            "age": 63,
            "sex": "M",
            "chief_complaint": "Crushing chest pain radiating to left arm with diaphoresis and shortness of breath",
            "comorbidities": ["hypertension", "cad_hf", "diabetes"],
            "pain_score": 9,
            "copd_scale2": False,
            "ground_truth_esi": 2,
            "status": "In Assessment",
            "assigned_zone": "High-Acuity Bed A1",
            "minutes_ago": 55,
            "history": [
                {"rr": 20, "spo2": 95, "supplemental_o2": False, "sbp": 106, "dbp": 68, "hr": 104, "temp_c": 36.7, "acvpu": "A", "offset": 55},
                {"rr": 22, "spo2": 94, "supplemental_o2": True, "sbp": 100, "dbp": 64, "hr": 112, "temp_c": 36.8, "acvpu": "A", "offset": 30},
                {"rr": 23, "spo2": 93, "supplemental_o2": True, "sbp": 96, "dbp": 62, "hr": 116, "temp_c": 36.8, "acvpu": "A", "offset": 8},
            ],
        },
        {
            "mrn": "NT-2026-1004",
            "full_name": "Mariam Joseph",
            "age": 69,
            "sex": "F",
            "chief_complaint": "Sudden facial droop, slurred speech, and one-sided weakness (FAST positive)",
            "comorbidities": ["hypertension", "prior_stroke"],
            "pain_score": 2,
            "copd_scale2": False,
            "ground_truth_esi": 2,
            "status": "In Assessment",
            "assigned_zone": "High-Acuity Bed A3",
            "minutes_ago": 34,
            "history": [
                {"rr": 18, "spo2": 97, "supplemental_o2": False, "sbp": 188, "dbp": 102, "hr": 92, "temp_c": 36.8, "acvpu": "A", "offset": 34},
                {"rr": 19, "spo2": 96, "supplemental_o2": False, "sbp": 196, "dbp": 108, "hr": 96, "temp_c": 36.9, "acvpu": "A", "offset": 19},
                {"rr": 19, "spo2": 96, "supplemental_o2": False, "sbp": 194, "dbp": 106, "hr": 98, "temp_c": 36.9, "acvpu": "A", "offset": 6},
            ],
        },
        {
            "mrn": "NT-2026-1005",
            "full_name": "Vikramaditya Joshi",
            "age": 27,
            "sex": "M",
            "chief_complaint": "Road traffic accident with head injury and active bleeding from scalp laceration",
            "comorbidities": [],
            "pain_score": 8,
            "copd_scale2": False,
            "ground_truth_esi": 2,
            "status": "Treatment",
            "assigned_zone": "Trauma Bay 1",
            "minutes_ago": 48,
            "history": [
                {"rr": 22, "spo2": 95, "supplemental_o2": False, "sbp": 104, "dbp": 64, "hr": 118, "temp_c": 36.5, "acvpu": "A", "offset": 48},
                {"rr": 23, "spo2": 94, "supplemental_o2": True, "sbp": 100, "dbp": 62, "hr": 124, "temp_c": 36.4, "acvpu": "C", "offset": 24},
                {"rr": 22, "spo2": 96, "supplemental_o2": True, "sbp": 106, "dbp": 66, "hr": 114, "temp_c": 36.6, "acvpu": "A", "offset": 9},
            ],
        },
        {
            "mrn": "NT-2026-1006",
            "full_name": "Harpreet Singh Gill",
            "age": 75,
            "sex": "M",
            "chief_complaint": "COPD exacerbation with worsening dyspnea and audible wheeze, no chest pain",
            "comorbidities": ["copd_asthma", "hypertension"],
            "pain_score": 3,
            "copd_scale2": True,
            "ground_truth_esi": 2,
            "status": "Admitted",
            "assigned_zone": "High-Acuity Bed B2",
            "minutes_ago": 95,
            "history": [
                {"rr": 23, "spo2": 87, "supplemental_o2": False, "sbp": 144, "dbp": 86, "hr": 104, "temp_c": 37.6, "acvpu": "A", "offset": 95},
                {"rr": 26, "spo2": 89, "supplemental_o2": True, "sbp": 138, "dbp": 82, "hr": 110, "temp_c": 37.8, "acvpu": "A", "offset": 50},
                {"rr": 25, "spo2": 90, "supplemental_o2": True, "sbp": 136, "dbp": 82, "hr": 108, "temp_c": 37.8, "acvpu": "A", "offset": 12},
            ],
        },
        {
            "mrn": "NT-2026-1007",
            "full_name": "Sneha Chatterjee",
            "age": 41,
            "sex": "F",
            "chief_complaint": "Severe abdominal pain in right lower quadrant with vomiting and low-grade fever",
            "comorbidities": [],
            "pain_score": 7,
            "copd_scale2": False,
            "ground_truth_esi": 3,
            "status": "Waiting",
            "assigned_zone": "Acute Care Pod B",
            "minutes_ago": 68,
            "history": [
                {"rr": 18, "spo2": 98, "supplemental_o2": False, "sbp": 124, "dbp": 78, "hr": 94, "temp_c": 37.8, "acvpu": "A", "offset": 68},
                {"rr": 19, "spo2": 98, "supplemental_o2": False, "sbp": 126, "dbp": 80, "hr": 98, "temp_c": 38.1, "acvpu": "A", "offset": 35},
                {"rr": 20, "spo2": 97, "supplemental_o2": False, "sbp": 122, "dbp": 76, "hr": 102, "temp_c": 38.2, "acvpu": "A", "offset": 11},
            ],
        },
        {
            "mrn": "NT-2026-1008",
            "full_name": "Mohammed Farooq",
            "age": 56,
            "sex": "M",
            "chief_complaint": "Productive cough, fever, and mild shortness of breath for 3 days, no chest pain",
            "comorbidities": ["diabetes", "hypertension"],
            "pain_score": 3,
            "copd_scale2": False,
            "ground_truth_esi": 3,
            "status": "In Assessment",
            "assigned_zone": "Acute Care Pod C",
            "minutes_ago": 80,
            "history": [
                {"rr": 21, "spo2": 95, "supplemental_o2": False, "sbp": 134, "dbp": 82, "hr": 96, "temp_c": 38.4, "acvpu": "A", "offset": 80},
                {"rr": 22, "spo2": 94, "supplemental_o2": False, "sbp": 132, "dbp": 80, "hr": 100, "temp_c": 38.6, "acvpu": "A", "offset": 40},
                {"rr": 21, "spo2": 95, "supplemental_o2": False, "sbp": 130, "dbp": 78, "hr": 94, "temp_c": 38.3, "acvpu": "A", "offset": 15},
            ],
        },
        {
            "mrn": "NT-2026-1009",
            "full_name": "Priya Venkatesh",
            "age": 29,
            "sex": "F",
            "chief_complaint": "Flank pain radiating to groin with nausea, suspected renal colic, no fever",
            "comorbidities": [],
            "pain_score": 6,
            "copd_scale2": False,
            "ground_truth_esi": 3,
            "status": "Waiting",
            "assigned_zone": "Acute Care Pod A",
            "minutes_ago": 52,
            "history": [
                {"rr": 18, "spo2": 99, "supplemental_o2": False, "sbp": 128, "dbp": 82, "hr": 92, "temp_c": 36.8, "acvpu": "A", "offset": 52},
                {"rr": 19, "spo2": 98, "supplemental_o2": False, "sbp": 132, "dbp": 84, "hr": 96, "temp_c": 36.8, "acvpu": "A", "offset": 18},
            ],
        },
        {
            "mrn": "NT-2026-1010",
            "full_name": "Daniel Fernandez",
            "age": 38,
            "sex": "M",
            "chief_complaint": "Forearm laceration from kitchen knife, bleeding controlled, needs sutures",
            "comorbidities": [],
            "pain_score": 4,
            "copd_scale2": False,
            "ground_truth_esi": 4,
            "status": "Waiting",
            "assigned_zone": "Fast-Track Clinic",
            "minutes_ago": 64,
            "history": [
                {"rr": 16, "spo2": 99, "supplemental_o2": False, "sbp": 122, "dbp": 76, "hr": 78, "temp_c": 36.7, "acvpu": "A", "offset": 64},
                {"rr": 15, "spo2": 99, "supplemental_o2": False, "sbp": 120, "dbp": 74, "hr": 76, "temp_c": 36.7, "acvpu": "A", "offset": 20},
            ],
        },
        {
            "mrn": "NT-2026-1011",
            "full_name": "Lakshmi Narayanan",
            "age": 66,
            "sex": "F",
            "chief_complaint": "Mild dizziness and migraine headache since morning, no weakness, no slurred speech",
            "comorbidities": ["hypertension"],
            "pain_score": 5,
            "copd_scale2": False,
            "ground_truth_esi": 4,
            "status": "Waiting",
            "assigned_zone": "Fast-Track Clinic",
            "minutes_ago": 74,
            "history": [
                {"rr": 16, "spo2": 98, "supplemental_o2": False, "sbp": 146, "dbp": 88, "hr": 82, "temp_c": 36.8, "acvpu": "A", "offset": 74},
                {"rr": 16, "spo2": 98, "supplemental_o2": False, "sbp": 142, "dbp": 86, "hr": 79, "temp_c": 36.8, "acvpu": "A", "offset": 25},
            ],
        },
        {
            "mrn": "NT-2026-1012",
            "full_name": "Rohan Malhotra",
            "age": 22,
            "sex": "M",
            "chief_complaint": "Mild cough, sore throat, and runny nose for 2 days, no chest pain, no dyspnea",
            "comorbidities": [],
            "pain_score": 1,
            "copd_scale2": False,
            "ground_truth_esi": 5,
            "status": "Discharged",
            "assigned_zone": "Minor Stream / OPD",
            "minutes_ago": 110,
            "history": [
                {"rr": 15, "spo2": 99, "supplemental_o2": False, "sbp": 116, "dbp": 74, "hr": 72, "temp_c": 36.7, "acvpu": "A", "offset": 110},
                {"rr": 14, "spo2": 99, "supplemental_o2": False, "sbp": 118, "dbp": 75, "hr": 70, "temp_c": 36.8, "acvpu": "A", "offset": 45},
            ],
        },
    ]


# ---------------------------------------------------------------------------
# Schema Initialization & Seeding
# ---------------------------------------------------------------------------

def init_db(db_path: Path = DEFAULT_DB_PATH, seed: bool = True) -> None:
    """Create schema if missing and optionally seed 12 realistic cases when empty."""
    with _connect(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS patients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mrn TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                age INTEGER NOT NULL,
                sex TEXT NOT NULL,
                chief_complaint TEXT NOT NULL,
                comorbidities TEXT NOT NULL DEFAULT '[]',
                pain_score INTEGER NOT NULL DEFAULT 0,
                copd_scale2 INTEGER NOT NULL DEFAULT 0,
                ground_truth_esi INTEGER,
                predicted_esi INTEGER NOT NULL,
                effective_esi INTEGER NOT NULL,
                news2_score INTEGER NOT NULL,
                deterioration_prob REAL NOT NULL,
                risk_band TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Waiting',
                assigned_zone TEXT NOT NULL,
                latest_vitals TEXT NOT NULL,
                assessment_json TEXT NOT NULL,
                clinician_override_esi INTEGER,
                override_reason TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS vitals_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                rr INTEGER NOT NULL,
                spo2 INTEGER NOT NULL,
                supplemental_o2 INTEGER NOT NULL,
                sbp INTEGER NOT NULL,
                dbp INTEGER NOT NULL,
                hr INTEGER NOT NULL,
                temp_c REAL NOT NULL,
                acvpu TEXT NOT NULL,
                pain_score INTEGER NOT NULL DEFAULT 0,
                copd_scale2 INTEGER NOT NULL DEFAULT 0,
                news2_score INTEGER NOT NULL,
                deterioration_prob REAL NOT NULL,
                recorded_by TEXT NOT NULL DEFAULT 'Triage Nurse',
                recorded_at TEXT NOT NULL,
                FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS override_audit (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                previous_esi INTEGER NOT NULL,
                new_esi INTEGER NOT NULL,
                reason TEXT NOT NULL,
                clinician_name TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_patients_effective_esi ON patients(effective_esi, news2_score DESC);
            CREATE INDEX IF NOT EXISTS idx_vitals_patient ON vitals_history(patient_id, recorded_at ASC);
            CREATE INDEX IF NOT EXISTS idx_override_patient ON override_audit(patient_id, created_at DESC);
            """
        )

        if seed:
            count = conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0]
            if count == 0:
                _seed_initial_records(conn)
        conn.commit()


def _seed_initial_records(conn: sqlite3.Connection) -> None:
    now = datetime.now(timezone.utc)
    nurse_names = ["RN Anita Menon", "RN Karthik Raj", "RN Priya Nair", "RN Deepak Verma"]

    for idx, item in enumerate(_seed_patients_data()):
        latest_h = item["history"][-1]
        latest_vitals = {
            k: latest_h[k]
            for k in ("rr", "spo2", "supplemental_o2", "sbp", "dbp", "hr", "temp_c", "acvpu")
        }
        assessment = assess_patient({
            "age": item["age"],
            "sex": item["sex"],
            "chief_complaint": item["chief_complaint"],
            "comorbidities": item["comorbidities"],
            "pain_score": item["pain_score"],
            "copd_scale2": item["copd_scale2"],
            "vitals": latest_vitals,
        })
        created_at = _utc_iso(now - timedelta(minutes=item["minutes_ago"]))
        updated_at = _utc_iso(now - timedelta(minutes=latest_h["offset"]))

        cur = conn.execute(
            """
            INSERT INTO patients (
                mrn, full_name, age, sex, chief_complaint, comorbidities, pain_score,
                copd_scale2, ground_truth_esi, predicted_esi, effective_esi,
                news2_score, deterioration_prob, risk_band, status, assigned_zone,
                latest_vitals, assessment_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item["mrn"],
                item["full_name"],
                item["age"],
                item["sex"],
                item["chief_complaint"],
                json.dumps(item["comorbidities"]),
                item["pain_score"],
                1 if item["copd_scale2"] else 0,
                item["ground_truth_esi"],
                assessment["esi_level"],
                assessment["esi_level"],
                assessment["news2"]["total"],
                assessment["deterioration"]["probability"],
                assessment["deterioration"]["risk_band"],
                item["status"],
                item["assigned_zone"],
                json.dumps(assessment["news2"]["normalized_vitals"]),
                json.dumps(assessment),
                created_at,
                updated_at,
            ),
        )
        patient_id = cur.lastrowid

        for h in item["history"]:
            h_vitals = {
                k: h[k]
                for k in ("rr", "spo2", "supplemental_o2", "sbp", "dbp", "hr", "temp_c", "acvpu")
            }
            h_assessment = assess_patient({
                "age": item["age"],
                "sex": item["sex"],
                "chief_complaint": item["chief_complaint"],
                "comorbidities": item["comorbidities"],
                "pain_score": item["pain_score"],
                "copd_scale2": item["copd_scale2"],
                "vitals": h_vitals,
            })
            conn.execute(
                """
                INSERT INTO vitals_history (
                    patient_id, rr, spo2, supplemental_o2, sbp, dbp, hr, temp_c, acvpu,
                    pain_score, copd_scale2, news2_score, deterioration_prob, recorded_by, recorded_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    patient_id,
                    h["rr"],
                    h["spo2"],
                    1 if h["supplemental_o2"] else 0,
                    h["sbp"],
                    h["dbp"],
                    h["hr"],
                    h["temp_c"],
                    h["acvpu"],
                    item["pain_score"],
                    1 if item["copd_scale2"] else 0,
                    h_assessment["news2"]["total"],
                    h_assessment["deterioration"]["probability"],
                    nurse_names[idx % len(nurse_names)],
                    _utc_iso(now - timedelta(minutes=h["offset"])),
                ),
            )

        # Seed two realistic clinician overrides for demo audit log richness
        if item["mrn"] == "NT-2026-1009":
            conn.execute(
                """
                INSERT INTO override_audit (patient_id, previous_esi, new_esi, reason, clinician_name, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    patient_id,
                    assessment["esi_level"],
                    2,
                    "Upgraded after bedside ultrasound raised concern for obstructive pyelonephritis risk.",
                    "Dr. Shalini Krishnan, MD (EM)",
                    _utc_iso(now - timedelta(minutes=10)),
                ),
            )
            conn.execute(
                "UPDATE patients SET clinician_override_esi = 2, effective_esi = 2, override_reason = ? WHERE id = ?",
                ("Upgraded after bedside ultrasound raised concern for obstructive pyelonephritis risk.", patient_id),
            )
        elif item["mrn"] == "NT-2026-1011":
            conn.execute(
                """
                INSERT INTO override_audit (patient_id, previous_esi, new_esi, reason, clinician_name, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    patient_id,
                    assessment["esi_level"],
                    3,
                    "Elevated BP with age >65 and dizziness; upgraded for targeted non-contrast CT head.",
                    "Dr. Arvind Kulkarni, MD (EM)",
                    _utc_iso(now - timedelta(minutes=16)),
                ),
            )
            conn.execute(
                "UPDATE patients SET clinician_override_esi = 3, effective_esi = 3, override_reason = ? WHERE id = ?",
                ("Elevated BP with age >65 and dizziness; upgraded for targeted non-contrast CT head.", patient_id),
            )


# ---------------------------------------------------------------------------
# Serialization Helpers
# ---------------------------------------------------------------------------

def _row_to_patient(row: sqlite3.Row, include_details: bool = False) -> Dict[str, Any]:
    assessment = json.loads(row["assessment_json"])
    latest_vitals = json.loads(row["latest_vitals"])
    comorbidities = json.loads(row["comorbidities"])
    eff_esi = int(row["effective_esi"])
    eff_meta = ESI_META.get(eff_esi, ESI_META[5])

    data: Dict[str, Any] = {
        "id": row["id"],
        "mrn": row["mrn"],
        "full_name": row["full_name"],
        "age": row["age"],
        "sex": row["sex"],
        "chief_complaint": row["chief_complaint"],
        "comorbidities": comorbidities,
        "pain_score": row["pain_score"],
        "copd_scale2": bool(row["copd_scale2"]),
        "ground_truth_esi": row["ground_truth_esi"],
        "predicted_esi": row["predicted_esi"],
        "effective_esi": eff_esi,
        "effective_esi_label": eff_meta["label"],
        "effective_esi_color": eff_meta["color"],
        "effective_target_time": eff_meta["target_time"],
        "news2_score": row["news2_score"],
        "deterioration_prob": row["deterioration_prob"],
        "deterioration_pct": round(row["deterioration_prob"] * 100.0, 1),
        "risk_band": row["risk_band"],
        "status": row["status"],
        "assigned_zone": row["assigned_zone"],
        "latest_vitals": latest_vitals,
        "clinician_override_esi": row["clinician_override_esi"],
        "override_reason": row["override_reason"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "nlp_flags": [
            {"label": f["label"], "severity": f["severity"], "matched_term": f["matched_term"]}
            for f in assessment.get("nlp", {}).get("flags", [])
        ],
    }
    if include_details:
        data["assessment"] = assessment
    return data


def _generate_mrn(conn: sqlite3.Connection) -> str:
    year = datetime.now(timezone.utc).year
    row = conn.execute("SELECT MAX(id) FROM patients").fetchone()
    next_num = 1001 + (row[0] or 0)
    candidate = f"NT-{year}-{next_num}"
    while conn.execute("SELECT 1 FROM patients WHERE mrn = ?", (candidate,)).fetchone():
        next_num += 1
        candidate = f"NT-{year}-{next_num}"
    return candidate


# ---------------------------------------------------------------------------
# CRUD Operations
# ---------------------------------------------------------------------------

def list_patients(
    db_path: Path = DEFAULT_DB_PATH,
    esi: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    sort: str = "priority",
) -> List[Dict[str, Any]]:
    clauses: List[str] = []
    params: List[Any] = []

    if esi is not None:
        clauses.append("effective_esi = ?")
        params.append(int(esi))
    if status and status.lower() != "all":
        clauses.append("status = ?")
        params.append(status)
    if search:
        like = f"%{search.strip()}%"
        clauses.append("(full_name LIKE ? OR mrn LIKE ? OR chief_complaint LIKE ? OR assigned_zone LIKE ?)")
        params.extend([like, like, like, like])

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    order_map = {
        "priority": "effective_esi ASC, news2_score DESC, deterioration_prob DESC, updated_at DESC",
        "news2": "news2_score DESC, effective_esi ASC, deterioration_prob DESC",
        "risk": "deterioration_prob DESC, effective_esi ASC",
        "recent": "updated_at DESC, id DESC",
        "name": "full_name ASC",
    }
    order_sql = order_map.get(sort, order_map["priority"])

    with _connect(db_path) as conn:
        rows = conn.execute(
            f"SELECT * FROM patients {where_sql} ORDER BY {order_sql}",
            params,
        ).fetchall()
        patients = [_row_to_patient(r, include_details=False) for r in rows]

        # Attach tiny NEWS2 sparkline values for the queue table
        for p in patients:
            hist = conn.execute(
                "SELECT news2_score FROM vitals_history WHERE patient_id = ? ORDER BY recorded_at ASC, id ASC",
                (p["id"],),
            ).fetchall()
            scores = [h["news2_score"] for h in hist]
            p["news2_trend"] = scores
            if len(scores) >= 2:
                diff = scores[-1] - scores[-2]
                p["news2_delta"] = diff
            else:
                p["news2_delta"] = 0
        return patients


def get_patient(patient_id: int, db_path: Path = DEFAULT_DB_PATH) -> Optional[Dict[str, Any]]:
    with _connect(db_path) as conn:
        row = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
        if not row:
            return None
        patient = _row_to_patient(row, include_details=True)

        vitals_rows = conn.execute(
            "SELECT * FROM vitals_history WHERE patient_id = ? ORDER BY recorded_at ASC, id ASC",
            (patient_id,),
        ).fetchall()
        patient["vitals_history"] = [
            {
                "id": vr["id"],
                "rr": vr["rr"],
                "spo2": vr["spo2"],
                "supplemental_o2": bool(vr["supplemental_o2"]),
                "sbp": vr["sbp"],
                "dbp": vr["dbp"],
                "hr": vr["hr"],
                "temp_c": vr["temp_c"],
                "acvpu": vr["acvpu"],
                "pain_score": vr["pain_score"],
                "copd_scale2": bool(vr["copd_scale2"]),
                "news2_score": vr["news2_score"],
                "deterioration_prob": vr["deterioration_prob"],
                "deterioration_pct": round(vr["deterioration_prob"] * 100.0, 1),
                "recorded_by": vr["recorded_by"],
                "recorded_at": vr["recorded_at"],
            }
            for vr in vitals_rows
        ]

        override_rows = conn.execute(
            "SELECT * FROM override_audit WHERE patient_id = ? ORDER BY created_at DESC, id DESC",
            (patient_id,),
        ).fetchall()
        patient["override_audit"] = [
            {
                "id": ov["id"],
                "previous_esi": ov["previous_esi"],
                "new_esi": ov["new_esi"],
                "reason": ov["reason"],
                "clinician_name": ov["clinician_name"],
                "created_at": ov["created_at"],
            }
            for ov in override_rows
        ]
        return patient


def create_patient(payload: Dict[str, Any], db_path: Path = DEFAULT_DB_PATH) -> Dict[str, Any]:
    full_name = str(payload.get("full_name", "")).strip()
    if not full_name:
        raise ValueError("full_name is required")
    chief_complaint = str(payload.get("chief_complaint", "")).strip()
    if not chief_complaint:
        raise ValueError("chief_complaint is required")

    assessment = assess_patient(payload)
    dem = assessment["demographics"]
    vitals = assessment["news2"]["normalized_vitals"]
    now_iso = _utc_iso()

    status = str(payload.get("status", "Waiting")).strip()
    if status not in VALID_STATUSES:
        status = "Waiting"

    gt_esi_raw = payload.get("ground_truth_esi")
    ground_truth_esi: Optional[int] = None
    if gt_esi_raw is not None and gt_esi_raw != "":
        gt_val = int(gt_esi_raw)
        if gt_val not in {1, 2, 3, 4, 5}:
            raise ValueError("ground_truth_esi must be between 1 and 5")
        ground_truth_esi = gt_val

    assigned_zone = str(payload.get("assigned_zone", "")).strip() or _zone_for_esi(assessment["esi_level"])
    recorded_by = str(payload.get("recorded_by", "Triage Nurse")).strip() or "Triage Nurse"

    with _connect(db_path) as conn:
        mrn = str(payload.get("mrn", "")).strip() or _generate_mrn(conn)
        cur = conn.execute(
            """
            INSERT INTO patients (
                mrn, full_name, age, sex, chief_complaint, comorbidities, pain_score,
                copd_scale2, ground_truth_esi, predicted_esi, effective_esi,
                news2_score, deterioration_prob, risk_band, status, assigned_zone,
                latest_vitals, assessment_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                mrn,
                full_name,
                dem["age"],
                dem["sex"],
                chief_complaint,
                json.dumps(dem["comorbidities"]),
                dem["pain_score"],
                1 if dem["copd_scale2"] else 0,
                ground_truth_esi,
                assessment["esi_level"],
                assessment["esi_level"],
                assessment["news2"]["total"],
                assessment["deterioration"]["probability"],
                assessment["deterioration"]["risk_band"],
                status,
                assigned_zone,
                json.dumps(vitals),
                json.dumps(assessment),
                now_iso,
                now_iso,
            ),
        )
        patient_id = cur.lastrowid

        conn.execute(
            """
            INSERT INTO vitals_history (
                patient_id, rr, spo2, supplemental_o2, sbp, dbp, hr, temp_c, acvpu,
                pain_score, copd_scale2, news2_score, deterioration_prob, recorded_by, recorded_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                patient_id,
                vitals["rr"],
                vitals["spo2"],
                1 if vitals["supplemental_o2"] else 0,
                vitals["sbp"],
                vitals["dbp"],
                vitals["hr"],
                vitals["temp_c"],
                vitals["acvpu"],
                dem["pain_score"],
                1 if dem["copd_scale2"] else 0,
                assessment["news2"]["total"],
                assessment["deterioration"]["probability"],
                recorded_by,
                now_iso,
            ),
        )
        conn.commit()
    return get_patient(patient_id, db_path=db_path)  # type: ignore[return-value]


def update_patient(patient_id: int, payload: Dict[str, Any], db_path: Path = DEFAULT_DB_PATH) -> Optional[Dict[str, Any]]:
    with _connect(db_path) as conn:
        row = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
        if not row:
            return None

        full_name = str(payload.get("full_name", row["full_name"])).strip() or row["full_name"]
        chief_complaint = str(payload.get("chief_complaint", row["chief_complaint"])).strip() or row["chief_complaint"]
        age = payload.get("age", row["age"])
        sex = payload.get("sex", row["sex"])
        pain_score = payload.get("pain_score", row["pain_score"])
        copd_scale2 = payload.get("copd_scale2", bool(row["copd_scale2"]))
        comorbidities = payload.get("comorbidities", json.loads(row["comorbidities"]))
        vitals = payload.get("vitals", json.loads(row["latest_vitals"]))

        status = str(payload.get("status", row["status"])).strip()
        if status not in VALID_STATUSES:
            raise ValueError(f"Invalid status {status!r}. Allowed: {sorted(VALID_STATUSES)}")
        assigned_zone = str(payload.get("assigned_zone", row["assigned_zone"])).strip() or row["assigned_zone"]

        gt_esi = row["ground_truth_esi"]
        if "ground_truth_esi" in payload:
            raw_gt = payload["ground_truth_esi"]
            if raw_gt is None or raw_gt == "":
                gt_esi = None
            else:
                gt_val = int(raw_gt)
                if gt_val not in {1, 2, 3, 4, 5}:
                    raise ValueError("ground_truth_esi must be between 1 and 5")
                gt_esi = gt_val

        assessment = assess_patient({
            "age": age,
            "sex": sex,
            "chief_complaint": chief_complaint,
            "comorbidities": comorbidities,
            "pain_score": pain_score,
            "copd_scale2": copd_scale2,
            "vitals": vitals,
        })
        dem = assessment["demographics"]
        norm_v = assessment["news2"]["normalized_vitals"]
        override_esi = row["clinician_override_esi"]
        effective_esi = int(override_esi) if override_esi is not None else assessment["esi_level"]
        now_iso = _utc_iso()

        conn.execute(
            """
            UPDATE patients SET
                full_name = ?, age = ?, sex = ?, chief_complaint = ?, comorbidities = ?,
                pain_score = ?, copd_scale2 = ?, ground_truth_esi = ?,
                predicted_esi = ?, effective_esi = ?, news2_score = ?,
                deterioration_prob = ?, risk_band = ?, status = ?, assigned_zone = ?,
                latest_vitals = ?, assessment_json = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                full_name,
                dem["age"],
                dem["sex"],
                chief_complaint,
                json.dumps(dem["comorbidities"]),
                dem["pain_score"],
                1 if dem["copd_scale2"] else 0,
                gt_esi,
                assessment["esi_level"],
                effective_esi,
                assessment["news2"]["total"],
                assessment["deterioration"]["probability"],
                assessment["deterioration"]["risk_band"],
                status,
                assigned_zone,
                json.dumps(norm_v),
                json.dumps(assessment),
                now_iso,
                patient_id,
            ),
        )
        conn.commit()
    return get_patient(patient_id, db_path=db_path)


def delete_patient(patient_id: int, db_path: Path = DEFAULT_DB_PATH) -> bool:
    with _connect(db_path) as conn:
        cur = conn.execute("DELETE FROM patients WHERE id = ?", (patient_id,))
        conn.commit()
        return cur.rowcount > 0


def add_vitals_reading(
    patient_id: int,
    payload: Dict[str, Any],
    db_path: Path = DEFAULT_DB_PATH,
) -> Optional[Dict[str, Any]]:
    with _connect(db_path) as conn:
        row = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
        if not row:
            return None

        vitals_in = payload.get("vitals") if isinstance(payload.get("vitals"), dict) else payload
        norm_v = normalize_vitals(vitals_in)
        pain_score = payload.get("pain_score", row["pain_score"])
        copd_scale2 = payload.get("copd_scale2", bool(row["copd_scale2"]))
        recorded_by = str(payload.get("recorded_by", "Triage Nurse")).strip() or "Triage Nurse"

        assessment = assess_patient({
            "age": row["age"],
            "sex": row["sex"],
            "chief_complaint": row["chief_complaint"],
            "comorbidities": json.loads(row["comorbidities"]),
            "pain_score": pain_score,
            "copd_scale2": copd_scale2,
            "vitals": norm_v,
        })
        now_iso = _utc_iso()
        dem = assessment["demographics"]

        conn.execute(
            """
            INSERT INTO vitals_history (
                patient_id, rr, spo2, supplemental_o2, sbp, dbp, hr, temp_c, acvpu,
                pain_score, copd_scale2, news2_score, deterioration_prob, recorded_by, recorded_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                patient_id,
                norm_v["rr"],
                norm_v["spo2"],
                1 if norm_v["supplemental_o2"] else 0,
                norm_v["sbp"],
                norm_v["dbp"],
                norm_v["hr"],
                norm_v["temp_c"],
                norm_v["acvpu"],
                dem["pain_score"],
                1 if dem["copd_scale2"] else 0,
                assessment["news2"]["total"],
                assessment["deterioration"]["probability"],
                recorded_by,
                now_iso,
            ),
        )

        # Keep existing override unless clearing explicitly requested
        override_esi = row["clinician_override_esi"]
        effective_esi = int(override_esi) if override_esi is not None else assessment["esi_level"]

        conn.execute(
            """
            UPDATE patients SET
                pain_score = ?, copd_scale2 = ?, predicted_esi = ?, effective_esi = ?,
                news2_score = ?, deterioration_prob = ?, risk_band = ?,
                latest_vitals = ?, assessment_json = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                dem["pain_score"],
                1 if dem["copd_scale2"] else 0,
                assessment["esi_level"],
                effective_esi,
                assessment["news2"]["total"],
                assessment["deterioration"]["probability"],
                assessment["deterioration"]["risk_band"],
                json.dumps(norm_v),
                json.dumps(assessment),
                now_iso,
                patient_id,
            ),
        )
        conn.commit()
    return get_patient(patient_id, db_path=db_path)


def add_override(
    patient_id: int,
    payload: Dict[str, Any],
    db_path: Path = DEFAULT_DB_PATH,
) -> Optional[Dict[str, Any]]:
    new_esi_raw = payload.get("new_esi")
    if new_esi_raw is None:
        raise ValueError("new_esi is required")
    new_esi = int(new_esi_raw)
    if new_esi not in {1, 2, 3, 4, 5}:
        raise ValueError("new_esi must be between 1 and 5")

    reason = str(payload.get("reason", "")).strip()
    if len(reason) < 5:
        raise ValueError("reason must be at least 5 characters explaining the clinical override")
    clinician_name = str(payload.get("clinician_name", "Attending Clinician")).strip() or "Attending Clinician"
    now_iso = _utc_iso()

    with _connect(db_path) as conn:
        row = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
        if not row:
            return None

        prev_esi = int(row["effective_esi"])
        conn.execute(
            """
            INSERT INTO override_audit (patient_id, previous_esi, new_esi, reason, clinician_name, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (patient_id, prev_esi, new_esi, reason, clinician_name, now_iso),
        )
        conn.execute(
            """
            UPDATE patients SET
                clinician_override_esi = ?, effective_esi = ?, override_reason = ?, updated_at = ?
            WHERE id = ?
            """,
            (new_esi, new_esi, reason, now_iso, patient_id),
        )
        conn.commit()
    return get_patient(patient_id, db_path=db_path)


# ---------------------------------------------------------------------------
# Dashboard, Metrics & CSV Export
# ---------------------------------------------------------------------------

def get_validation_metrics(db_path: Path = DEFAULT_DB_PATH) -> Dict[str, Any]:
    with _connect(db_path) as conn:
        rows = conn.execute(
            "SELECT id, mrn, full_name, ground_truth_esi, predicted_esi, effective_esi, news2_score, deterioration_prob "
            "FROM patients WHERE ground_truth_esi IS NOT NULL"
        ).fetchall()
        records = [dict(r) for r in rows]
        model_metrics = compute_validation_metrics(records)

        # Also count override audits
        override_count = conn.execute("SELECT COUNT(*) FROM override_audit").fetchone()[0]
        total_readings = conn.execute("SELECT COUNT(*) FROM vitals_history").fetchone()[0]

        disagreements = [
            {
                "id": r["id"],
                "mrn": r["mrn"],
                "full_name": r["full_name"],
                "ground_truth_esi": r["ground_truth_esi"],
                "predicted_esi": r["predicted_esi"],
                "effective_esi": r["effective_esi"],
                "news2_score": r["news2_score"],
                "deterioration_pct": round(r["deterioration_prob"] * 100.0, 1),
            }
            for r in records
            if r["ground_truth_esi"] != r["predicted_esi"]
        ]

        return {
            **model_metrics,
            "override_audit_count": override_count,
            "total_vitals_readings": total_readings,
            "disagreements": disagreements,
        }


def get_dashboard_data(db_path: Path = DEFAULT_DB_PATH) -> Dict[str, Any]:
    patients = list_patients(db_path=db_path, sort="priority")
    active = [p for p in patients if p["status"] != "Discharged"]
    critical = [p for p in active if p["effective_esi"] <= 2]
    high_news2 = [p for p in active if p["news2_score"] >= 7]

    avg_risk = round(
        sum(p["deterioration_pct"] for p in active) / len(active), 1
    ) if active else 0.0
    avg_news2 = round(
        sum(p["news2_score"] for p in active) / len(active), 1
    ) if active else 0.0

    esi_dist = []
    for lvl in range(1, 6):
        count = sum(1 for p in patients if p["effective_esi"] == lvl)
        esi_dist.append({
            "esi_level": lvl,
            "label": ESI_META[lvl]["label"],
            "color": ESI_META[lvl]["color"],
            "count": count,
            "percent": round((count / len(patients)) * 100.0, 1) if patients else 0.0,
        })

    status_counts: Dict[str, int] = {}
    for p in patients:
        status_counts[p["status"]] = status_counts.get(p["status"], 0) + 1

    with _connect(db_path) as conn:
        override_count = conn.execute("SELECT COUNT(*) FROM override_audit").fetchone()[0]
        total_readings = conn.execute("SELECT COUNT(*) FROM vitals_history").fetchone()[0]
        recent_overrides = [
            dict(r)
            for r in conn.execute(
                """
                SELECT o.id, o.patient_id, p.full_name, p.mrn, o.previous_esi, o.new_esi,
                       o.reason, o.clinician_name, o.created_at
                FROM override_audit o
                JOIN patients p ON p.id = o.patient_id
                ORDER BY o.created_at DESC, o.id DESC
                LIMIT 5
                """
            ).fetchall()
        ]

    metrics = get_validation_metrics(db_path=db_path)

    return {
        "kpis": {
            "total_patients": len(patients),
            "active_queue": len(active),
            "critical_esi_1_2": len(critical),
            "high_news2_count": len(high_news2),
            "avg_deterioration_pct": avg_risk,
            "avg_news2": avg_news2,
            "override_count": override_count,
            "total_vitals_readings": total_readings,
            "exact_esi_accuracy_pct": round(metrics["exact_accuracy"] * 100.0, 1),
            "within_one_accuracy_pct": round(metrics["within_one_accuracy"] * 100.0, 1),
            "high_acuity_sensitivity_pct": round(metrics["binary_high_acuity"]["sensitivity"] * 100.0, 1),
        },
        "esi_distribution": esi_dist,
        "status_counts": status_counts,
        "recent_overrides": recent_overrides,
        "high_risk_alerts": [p for p in active if p["effective_esi"] <= 2 or p["news2_score"] >= 7][:5],
        "generated_at": _utc_iso(),
    }


def export_patients_csv(db_path: Path = DEFAULT_DB_PATH) -> str:
    patients = list_patients(db_path=db_path, sort="priority")
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "MRN", "Patient Name", "Age", "Sex", "Chief Complaint", "Status", "Zone",
        "Predicted ESI", "Effective ESI", "Clinician Override ESI", "Ground Truth ESI",
        "NEWS2 Score", "Deterioration Prob (%)", "Risk Band",
        "RR (/min)", "SpO2 (%)", "Supplemental O2", "SBP", "DBP", "HR (bpm)",
        "Temp (C)", "ACVPU", "Pain (0-10)", "COPD Scale 2", "Updated At",
    ])
    for p in patients:
        v = p["latest_vitals"]
        writer.writerow([
            _csv_safe(p["mrn"]),
            _csv_safe(p["full_name"]),
            p["age"],
            _csv_safe(p["sex"]),
            _csv_safe(p["chief_complaint"]),
            _csv_safe(p["status"]),
            _csv_safe(p["assigned_zone"]),
            p["predicted_esi"],
            p["effective_esi"],
            "" if p["clinician_override_esi"] is None else p["clinician_override_esi"],
            "" if p["ground_truth_esi"] is None else p["ground_truth_esi"],
            p["news2_score"],
            p["deterioration_pct"],
            _csv_safe(p["risk_band"]),
            v["rr"],
            v["spo2"],
            "Yes" if v["supplemental_o2"] else "No",
            v["sbp"],
            v["dbp"],
            v["hr"],
            v["temp_c"],
            _csv_safe(v["acvpu"]),
            p["pain_score"],
            "Yes" if p["copd_scale2"] else "No",
            _csv_safe(p["updated_at"]),
        ])
    return buf.getvalue()
