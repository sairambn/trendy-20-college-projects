"""
Comprehensive unittest suite for NeuroTriage AI.

Covers:
  - NEWS2 clinical scoring edge cases (Scale 1 & COPD Scale 2, ACVPU, single-3 rule)
  - Red-flag NLP matcher & negation handling
  - ESI Level 1–5 classification
  - Explainable AI (XAI) additive attribution math consistency
  - Cohort confusion / validation metrics & Cohen's quadratic weighted kappa
  - SQLite DB CRUD, seeding, vitals history, override audit, CSV export formula safety
  - Live HTTP API round-trip on an ephemeral port (0)
"""

from __future__ import annotations

import json
import math
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener

_NO_PROXY_OPENER = build_opener(ProxyHandler({}))

from app.db import (
    add_override,
    add_vitals_reading,
    create_patient,
    delete_patient,
    export_patients_csv,
    get_dashboard_data,
    get_patient,
    get_validation_metrics,
    init_db,
    list_patients,
    update_patient,
)
from app.engine import (
    SAMPLE_PRESETS,
    analyze_chief_complaint,
    assess_patient,
    compute_news2,
    compute_validation_metrics,
)
from app.server import create_server


class TestNEWS2Engine(unittest.TestCase):
    def test_all_normal_vitals_score_zero(self):
        res = compute_news2({
            "rr": 16, "spo2": 98, "supplemental_o2": False,
            "sbp": 120, "dbp": 78, "hr": 74, "temp_c": 36.8, "acvpu": "A",
        })
        self.assertEqual(res["total"], 0)
        self.assertFalse(res["single_red_score"])
        self.assertEqual(res["risk_level"], "Low")

    def test_extreme_values_max_score(self):
        res = compute_news2({
            "rr": 30, "spo2": 85, "supplemental_o2": True,
            "sbp": 80, "dbp": 45, "hr": 140, "temp_c": 34.5, "acvpu": "U",
        })
        # rr=3, spo2=3, o2=2, sbp=3, hr=3, acvpu=3, temp=3 => 20
        self.assertEqual(res["total"], 20)
        self.assertTrue(res["single_red_score"])
        self.assertEqual(res["risk_level"], "High")

    def test_copd_scale2_hypercapnic_logic(self):
        # SpO2 90% is 0 on Scale 2 (target 88-92%), but 3 on Scale 1!
        s1 = compute_news2({"rr": 16, "spo2": 90, "supplemental_o2": False, "sbp": 120, "hr": 76, "temp_c": 36.8, "acvpu": "A"}, copd_scale2=False)
        s2 = compute_news2({"rr": 16, "spo2": 90, "supplemental_o2": False, "sbp": 120, "hr": 76, "temp_c": 36.8, "acvpu": "A"}, copd_scale2=True)
        self.assertEqual(s1["breakdown"]["spo2"], 3)
        self.assertEqual(s2["breakdown"]["spo2"], 0)

        # SpO2 97% on supplemental O2 scores 3 on Scale 2, 0 on room air
        s2_o2 = compute_news2({"rr": 16, "spo2": 97, "supplemental_o2": True, "sbp": 120, "hr": 76, "temp_c": 36.8, "acvpu": "A"}, copd_scale2=True)
        s2_air = compute_news2({"rr": 16, "spo2": 97, "supplemental_o2": False, "sbp": 120, "hr": 76, "temp_c": 36.8, "acvpu": "A"}, copd_scale2=True)
        self.assertEqual(s2_o2["breakdown"]["spo2"], 3)
        self.assertEqual(s2_air["breakdown"]["spo2"], 0)

    def test_single_red_parameter_risk_band(self):
        # Only HR = 135 (+3), everything else normal => total 3, Low-Medium
        res = compute_news2({
            "rr": 16, "spo2": 98, "supplemental_o2": False,
            "sbp": 122, "hr": 135, "temp_c": 36.8, "acvpu": "A",
        })
        self.assertEqual(res["total"], 3)
        self.assertTrue(res["single_red_score"])
        self.assertEqual(res["risk_level"], "Low-Medium")

    def test_invalid_acvpu_and_out_of_range_raise(self):
        with self.assertRaises(ValueError):
            compute_news2({"rr": 16, "spo2": 98, "sbp": 120, "hr": 76, "temp_c": 36.8, "acvpu": "Z"})
        with self.assertRaises(ValueError):
            compute_news2({"rr": 200, "spo2": 98, "sbp": 120, "hr": 76, "temp_c": 36.8, "acvpu": "A"})


class TestNLPAndESIAndXAI(unittest.TestCase):
    def test_nlp_detects_red_flags_and_handles_negation(self):
        pos = analyze_chief_complaint("Crushing chest pain radiating to left arm with shortness of breath")
        cats = {f["category"] for f in pos["flags"]}
        self.assertIn("cardiac_acs", cats)
        self.assertIn("respiratory_distress", cats)
        self.assertTrue(pos["has_critical_flag"])

        neg = analyze_chief_complaint("Mild sore throat, no chest pain, denies shortness of breath")
        neg_cats = {f["category"] for f in neg["negated_flags"]}
        pos_cats = {f["category"] for f in neg["flags"]}
        self.assertIn("cardiac_acs", neg_cats)
        self.assertNotIn("cardiac_acs", pos_cats)
        self.assertNotIn("respiratory_distress", pos_cats)
        self.assertIn("low_acuity", pos_cats)

    def test_esi_classification_across_levels(self):
        # ESI-1: Septic shock preset
        septic = next(p["payload"] for p in SAMPLE_PRESETS if p["id"] == "septic_shock")
        r1 = assess_patient(septic)
        self.assertEqual(r1["esi_level"], 1)
        self.assertGreater(r1["deterioration"]["probability"], 0.80)

        # ESI-2: Acute Stroke FAST preset
        stroke = next(p["payload"] for p in SAMPLE_PRESETS if p["id"] == "acute_stroke")
        r2 = assess_patient(stroke)
        self.assertEqual(r2["esi_level"], 2)

        # ESI-3: Moderate abdominal pain
        r3 = assess_patient({
            "age": 41, "sex": "F",
            "chief_complaint": "Severe abdominal pain with vomiting",
            "pain_score": 7, "comorbidities": [],
            "vitals": {"rr": 19, "spo2": 97, "supplemental_o2": False, "sbp": 122, "dbp": 76, "hr": 100, "temp_c": 38.2, "acvpu": "A"},
        })
        self.assertEqual(r3["esi_level"], 3)

        # ESI-4: Simple laceration
        r4 = assess_patient({
            "age": 35, "sex": "M",
            "chief_complaint": "Forearm laceration bleeding controlled needs sutures",
            "pain_score": 4, "comorbidities": [],
            "vitals": {"rr": 15, "spo2": 99, "supplemental_o2": False, "sbp": 120, "dbp": 76, "hr": 76, "temp_c": 36.7, "acvpu": "A"},
        })
        self.assertEqual(r4["esi_level"], 4)

        # ESI-5: Stable URI preset
        uri = next(p["payload"] for p in SAMPLE_PRESETS if p["id"] == "stable_uri")
        r5 = assess_patient(uri)
        self.assertEqual(r5["esi_level"], 5)
        self.assertLess(r5["deterioration"]["probability"], 0.10)

    def test_xai_attribution_math_consistency(self):
        mi = next(p["payload"] for p in SAMPLE_PRESETS if p["id"] == "acute_mi")
        res = assess_patient(mi)
        xai = res["xai"]
        sum_phi = sum(a["contribution"] for a in xai["attributions"])
        expected_z = xai["base_logit"] + sum_phi
        self.assertAlmostEqual(xai["final_logit"], expected_z, places=2)
        sigmoid_p = 1.0 / (1.0 + math.exp(-xai["final_logit"]))
        self.assertAlmostEqual(res["deterioration"]["probability"], sigmoid_p, places=2)
        self.assertTrue(len(res["clinical_justification"]) > 30)
        self.assertTrue(len(res["recommended_actions"]) >= 2)


class TestValidationMetrics(unittest.TestCase):
    def test_perfect_predictions_kappa_one(self):
        records = [{"ground_truth_esi": i, "predicted_esi": i} for i in (1, 2, 3, 4, 5)]
        m = compute_validation_metrics(records)
        self.assertEqual(m["exact_accuracy"], 1.0)
        self.assertEqual(m["within_one_accuracy"], 1.0)
        self.assertEqual(m["weighted_kappa"], 1.0)
        self.assertEqual(m["binary_high_acuity"]["sensitivity"], 1.0)
        self.assertEqual(m["binary_high_acuity"]["specificity"], 1.0)

    def test_mixed_predictions_confusion_counts(self):
        records = [
            {"ground_truth_esi": 1, "predicted_esi": 1},
            {"ground_truth_esi": 2, "predicted_esi": 3},  # under-triage, FN
            {"ground_truth_esi": 4, "predicted_esi": 2},  # over-triage, FP
            {"ground_truth_esi": 5, "predicted_esi": 5},
        ]
        m = compute_validation_metrics(records)
        self.assertEqual(m["sample_count"], 4)
        self.assertEqual(m["exact_accuracy"], 0.5)
        self.assertEqual(m["under_triage_count"], 1)
        self.assertEqual(m["over_triage_count"], 1)
        self.assertEqual(m["binary_high_acuity"]["tp"], 1)
        self.assertEqual(m["binary_high_acuity"]["fn"], 1)
        self.assertEqual(m["binary_high_acuity"]["fp"], 1)
        self.assertEqual(m["binary_high_acuity"]["tn"], 1)


class TestDatabaseCRUD(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test_neurotriage.db"
        init_db(db_path=self.db_path, seed=True)

    def tearDown(self):
        self.tmp.cleanup()

    def test_seed_contains_twelve_patients_and_overrides(self):
        pts = list_patients(db_path=self.db_path)
        self.assertEqual(len(pts), 12)
        dash = get_dashboard_data(db_path=self.db_path)
        self.assertEqual(dash["kpis"]["total_patients"], 12)
        self.assertGreaterEqual(dash["kpis"]["override_count"], 2)
        metrics = get_validation_metrics(db_path=self.db_path)
        self.assertEqual(metrics["sample_count"], 12)

    def test_create_update_vitals_override_delete_and_csv(self):
        created = create_patient({
            "full_name": "=FormulaTest Patient",
            "age": 55, "sex": "M",
            "chief_complaint": "Chest pain and shortness of breath",
            "comorbidities": ["hypertension"],
            "pain_score": 8,
            "ground_truth_esi": 2,
            "vitals": {"rr": 22, "spo2": 94, "supplemental_o2": False, "sbp": 112, "dbp": 72, "hr": 106, "temp_c": 37.0, "acvpu": "A"},
        }, db_path=self.db_path)
        pid = created["id"]
        self.assertEqual(created["predicted_esi"], 2)
        self.assertEqual(len(created["vitals_history"]), 1)

        # Update status
        upd = update_patient(pid, {"status": "Treatment"}, db_path=self.db_path)
        self.assertEqual(upd["status"], "Treatment")

        # Add vitals reading
        v_upd = add_vitals_reading(pid, {
            "recorded_by": "RN Test",
            "vitals": {"rr": 28, "spo2": 89, "supplemental_o2": True, "sbp": 88, "dbp": 54, "hr": 132, "temp_c": 38.4, "acvpu": "C"},
        }, db_path=self.db_path)
        self.assertEqual(len(v_upd["vitals_history"]), 2)
        self.assertGreater(v_upd["news2_score"], created["news2_score"])

        # Add clinician override
        ov = add_override(pid, {
            "new_esi": 1,
            "clinician_name": "Dr. Tester",
            "reason": "Immediate escalation due to worsening shock vitals.",
        }, db_path=self.db_path)
        self.assertEqual(ov["effective_esi"], 1)
        self.assertEqual(len(ov["override_audit"]), 1)

        # CSV export escapes leading '='
        csv_text = export_patients_csv(db_path=self.db_path)
        self.assertIn("'=FormulaTest Patient", csv_text)

        # Delete
        self.assertTrue(delete_patient(pid, db_path=self.db_path))
        self.assertIsNone(get_patient(pid, db_path=self.db_path))


class TestLiveHTTPAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls.tmp.name) / "api_test.db"
        cls.server = create_server(host="127.0.0.1", port=0, db_path=cls.db_path, seed=True)
        cls.host, cls.port = cls.server.server_address
        cls.base = f"http://{cls.host}:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def _req(self, method: str, path: str, body: dict | None = None):
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"Content-Type": "application/json"} if body is not None else {}
        req = Request(self.base + path, data=data, headers=headers, method=method)
        with _NO_PROXY_OPENER.open(req, timeout=5) as resp:
            raw = resp.read()
            ctype = resp.headers.get("Content-Type", "")
            return resp.status, ctype, raw

    def test_end_to_end_api_roundtrip(self):
        # Health & static HTML
        status, ctype, raw = self._req("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)["status"], "ok")

        status, ctype, raw = self._req("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", ctype)
        self.assertIn(b"NeuroTriage", raw)

        # Dashboard, presets, metrics
        self.assertEqual(self._req("GET", "/api/presets")[0], 200)
        dash = json.loads(self._req("GET", "/api/dashboard")[2])
        self.assertEqual(dash["kpis"]["total_patients"], 12)
        metrics = json.loads(self._req("GET", "/api/metrics")[2])
        self.assertEqual(metrics["sample_count"], 12)

        # Stateless predict
        pred_payload = next(p["payload"] for p in SAMPLE_PRESETS if p["id"] == "acute_mi")
        pred = json.loads(self._req("POST", "/api/predict", pred_payload)[2])
        self.assertIn(pred["esi_level"], {1, 2})
        self.assertIn("attributions", pred["xai"])

        # POST -> GET -> PUT -> vitals -> override -> CSV -> DELETE
        created = json.loads(self._req("POST", "/api/patients", pred_payload)[2])
        pid = created["id"]
        self.assertEqual(self._req("GET", f"/api/patients/{pid}")[0], 200)
        upd = json.loads(self._req("PUT", f"/api/patients/{pid}", {"status": "In Assessment"})[2])
        self.assertEqual(upd["status"], "In Assessment")

        v_res = json.loads(self._req("POST", f"/api/patients/{pid}/vitals", {
            "recorded_by": "RN API",
            "vitals": {"rr": 24, "spo2": 92, "supplemental_o2": True, "sbp": 94, "dbp": 60, "hr": 120, "temp_c": 37.1, "acvpu": "A"},
        })[2])
        self.assertEqual(len(v_res["vitals_history"]), 2)

        ov_res = json.loads(self._req("POST", f"/api/patients/{pid}/override", {
            "new_esi": 1, "clinician_name": "Dr. API", "reason": "ST elevation noted on triage ECG.",
        })[2])
        self.assertEqual(ov_res["effective_esi"], 1)

        csv_status, csv_type, csv_raw = self._req("GET", "/api/export/csv")
        self.assertEqual(csv_status, 200)
        self.assertIn("text/csv", csv_type)
        self.assertIn(b"MRN", csv_raw)

        self.assertEqual(self._req("DELETE", f"/api/patients/{pid}")[0], 200)

        # 404 check on missing patient
        with self.assertRaises(HTTPError) as ctx:
            self._req("GET", "/api/patients/999999")
        self.assertEqual(ctx.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
