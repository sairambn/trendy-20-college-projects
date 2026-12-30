"""Comprehensive unittest suite for FinShield FraudAI.

Covers:
- Haversine great-circle distance & impossible travel velocity (>900 km/h)
- MAD-based Modified Z-score (outliers, normal, zero-MAD, empty history)
- Multi-signal ensemble scorer, XAI reason codes, card-testing burst, clamping
- Model Evaluation, Confusion Matrix, exact ROC curve & trapezoidal AUC bounds [0, 1]
- SQLite CRUD, deterministic seeding (8 customers / 30 txns), CSV injection escaping
- Full REST API integration on ephemeral port 0 + static file path traversal defense
"""

from __future__ import annotations

import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener

_DIRECT_OPENER = build_opener(ProxyHandler({}))

os.environ["FINSHIELD_QUIET"] = "1"

from app import db
from app.engine import (
    compute_travel_velocity,
    evaluate_model,
    haversine_km,
    modified_z_score,
    score_transaction,
)
from app.server import create_server


class TestEngineAlgorithms(unittest.TestCase):
    def setUp(self) -> None:
        self.customer = {
            "id": "CUST-TEST",
            "full_name": "Test User",
            "home_city": "Mumbai",
            "home_country": "IN",
            "home_lat": 19.0760,
            "home_lon": 72.8777,
            "typical_amounts": [1000, 1200, 1500, 1800, 2000, 2200, 2500, 2800],
            "active_hour_start": 8,
            "active_hour_end": 22,
            "known_devices": ["DEV-TRUSTED"],
        }

    def test_haversine_known_distance(self) -> None:
        # Mumbai to London is ~7,180–7,210 km
        dist = haversine_km(19.0760, 72.8777, 51.5074, -0.1278)
        self.assertGreater(dist, 7100.0)
        self.assertLess(dist, 7300.0)
        # Same point is 0
        self.assertAlmostEqual(haversine_km(19.0760, 72.8777, 19.0760, 72.8777), 0.0, places=5)
        # Antipodal points ~20,015 km
        anti = haversine_km(0.0, 0.0, 0.0, 180.0)
        self.assertAlmostEqual(anti, 20015.1, delta=5.0)

    def test_impossible_travel_velocity(self) -> None:
        prev = {"city": "Mumbai", "country": "IN", "lat": 19.0760, "lon": 72.8777, "timestamp": "2026-12-29T10:00:00Z"}
        # Mumbai -> London in 20 min => >21,000 km/h
        res = compute_travel_velocity(prev, 51.5074, -0.1278, "2026-12-29T10:20:00Z")
        self.assertTrue(res["is_impossible_travel"])
        self.assertGreater(res["speed_kmh"], 20000.0)

        # Mumbai -> London in 12 hours => ~600 km/h (NOT impossible >900 km/h)
        res_flight = compute_travel_velocity(prev, 51.5074, -0.1278, "2026-12-29T22:00:00Z")
        self.assertFalse(res_flight["is_impossible_travel"])
        self.assertGreater(res_flight["speed_kmh"], 550.0)
        self.assertLess(res_flight["speed_kmh"], 650.0)

        # Simultaneous teleport (>50 km, 0 sec) => impossible
        res_tp = compute_travel_velocity(prev, 28.6139, 77.2090, "2026-12-29T10:00:00Z")
        self.assertTrue(res_tp["is_impossible_travel"])

    def test_modified_z_score(self) -> None:
        z_norm, med, mad = modified_z_score(1900, self.customer["typical_amounts"])
        self.assertAlmostEqual(z_norm, 0.0, places=2)
        self.assertEqual(med, 1900.0)
        self.assertGreater(mad, 0.0)

        z_out, _m, _d = modified_z_score(50000, self.customer["typical_amounts"])
        self.assertGreater(z_out, 50.0)

        # Constant history zero-MAD fallback
        z_const, _m2, mad2 = modified_z_score(5000, [1000, 1000, 1000, 1000])
        self.assertEqual(mad2, 0.0)
        self.assertGreater(z_const, 5.0)

        # Empty history
        z_empty, _m3, _d3 = modified_z_score(500, [])
        self.assertEqual(z_empty, 0.0)

    def test_ensemble_normal_vs_impossible_travel(self) -> None:
        history = [
            {"id": "T1", "amount": 1800, "city": "Mumbai", "country": "IN", "lat": 19.0760, "lon": 72.8777, "timestamp": "2026-12-29T10:00:00Z"},
        ]
        normal_tx = {
            "amount": 1950,
            "merchant": "FreshMart",
            "mcc": "grocery",
            "channel": "POS_CHIP",
            "city": "Mumbai",
            "country": "IN",
            "ip_country": "IN",
            "lat": 19.0800,
            "lon": 72.8800,
            "is_new_device": False,
            "is_vpn_proxy": False,
            "timestamp": "2026-12-29T12:00:00Z",
            "local_hour": 14,
        }
        normal = score_transaction(normal_tx, self.customer, history)
        self.assertLess(normal["risk_score"], 30)
        self.assertEqual(normal["risk_tier"], "APPROVE")

        fraud_tx = {
            "amount": 145000,
            "merchant": "Luxury Watch Co",
            "mcc": "electronics_luxury",
            "channel": "POS_SWIPE",
            "city": "London",
            "country": "GB",
            "ip_country": "NL",
            "lat": 51.5074,
            "lon": -0.1278,
            "is_new_device": True,
            "is_vpn_proxy": True,
            "timestamp": "2026-12-29T10:20:00Z",
            "local_hour": 3,
        }
        fraud = score_transaction(fraud_tx, self.customer, history)
        self.assertGreaterEqual(fraud["risk_score"], 75)
        self.assertLessEqual(fraud["risk_score"], 100)
        self.assertEqual(fraud["risk_tier"], "BLOCK")
        self.assertTrue(fraud["telemetry"]["is_impossible_travel"])
        codes = {r["code"] for r in fraud["reason_codes"]}
        self.assertIn("IMPOSSIBLE_TRAVEL", codes)
        self.assertIn("AMOUNT_ZSCORE", codes)
        self.assertIn("DEVICE_NETWORK_RISK", codes)

    def test_card_testing_burst_detection(self) -> None:
        history = [
            {"id": "M1", "amount": 49, "city": "Mumbai", "country": "IN", "lat": 19.0760, "lon": 72.8777, "timestamp": "2026-12-29T01:10:00Z"},
            {"id": "M2", "amount": 99, "city": "Mumbai", "country": "IN", "lat": 19.0760, "lon": 72.8777, "timestamp": "2026-12-29T01:14:00Z"},
        ]
        probe_tx = {
            "amount": 75,
            "merchant": "VoucherProbe",
            "mcc": "gift_cards",
            "channel": "WEB_CNP",
            "city": "Mumbai",
            "country": "IN",
            "ip_country": "RU",
            "lat": 19.0760,
            "lon": 72.8777,
            "is_new_device": True,
            "is_vpn_proxy": True,
            "timestamp": "2026-12-29T01:18:00Z",
            "local_hour": 1,
        }
        res = score_transaction(probe_tx, self.customer, history)
        codes = {r["code"] for r in res["reason_codes"]}
        self.assertIn("CARD_TESTING_BURST", codes)
        self.assertIn("VELOCITY_BURST", codes)
        self.assertGreaterEqual(res["risk_score"], 75)

    def test_evaluate_model_roc_auc_bounds(self) -> None:
        perfect = [
            {"risk_score": 10, "is_fraud_label": 0, "amount": 1000},
            {"risk_score": 25, "is_fraud_label": 0, "amount": 2000},
            {"risk_score": 80, "is_fraud_label": 1, "amount": 50000},
            {"risk_score": 95, "is_fraud_label": 1, "amount": 90000},
        ]
        ev = evaluate_model(perfect, threshold=50.0, avg_fp_friction_inr=300.0)
        self.assertAlmostEqual(ev["metrics"]["auc"], 1.0, places=4)
        self.assertAlmostEqual(ev["metrics"]["f1"], 1.0, places=4)
        self.assertEqual(ev["confusion_matrix"], {"tp": 2, "fp": 0, "tn": 2, "fn": 0})
        self.assertEqual(ev["financial"]["fraud_prevented_inr"], 140000.0)
        self.assertEqual(ev["financial"]["net_savings_inr"], 140000.0)

        # Edge thresholds 0 & 100
        ev0 = evaluate_model(perfect, threshold=0.0)
        self.assertEqual(ev0["confusion_matrix"]["fn"], 0)
        self.assertEqual(ev0["confusion_matrix"]["tn"], 0)
        ev100 = evaluate_model(perfect, threshold=100.0)
        self.assertEqual(ev100["confusion_matrix"]["tp"], 0)
        self.assertEqual(ev100["confusion_matrix"]["fp"], 0)

        # Mixed overlap bounds check
        mixed = [
            {"risk_score": 20, "is_fraud_label": 0, "amount": 1000},
            {"risk_score": 60, "is_fraud_label": 0, "amount": 5000},
            {"risk_score": 50, "is_fraud_label": 1, "amount": 30000},
            {"risk_score": 85, "is_fraud_label": 1, "amount": 70000},
        ]
        ev_mix = evaluate_model(mixed, threshold=55.0)
        self.assertGreaterEqual(ev_mix["metrics"]["auc"], 0.0)
        self.assertLessEqual(ev_mix["metrics"]["auc"], 1.0)
        self.assertEqual(ev_mix["metrics"]["auc"], 0.75)


class TestDatabaseAndAPI(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmpdir.name) / "test_finshield.db"
        self.server = create_server(host="127.0.0.1", port=0, db_path=self.db_path)
        self.port = self.server.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        self.tmpdir.cleanup()

    def _request(self, method: str, path: str, body: dict | None = None) -> tuple[int, dict | str]:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"Content-Type": "application/json"} if body is not None else {}
        req = Request(f"{self.base_url}{path}", data=data, headers=headers, method=method)
        try:
            with _DIRECT_OPENER.open(req, timeout=5) as resp:
                raw = resp.read().decode("utf-8")
                ctype = resp.headers.get("Content-Type", "")
                if "application/json" in ctype:
                    return resp.status, json.loads(raw)
                return resp.status, raw
        except HTTPError as exc:
            raw = exc.read().decode("utf-8")
            try:
                return exc.code, json.loads(raw)
            except json.JSONDecodeError:
                return exc.code, raw

    def test_seed_counts_and_health(self) -> None:
        status, data = self._request("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["customers"], 8)
        self.assertEqual(data["transactions"], 30)

        status, dash = self._request("GET", "/api/dashboard")
        self.assertEqual(status, 200)
        self.assertGreater(dash["kpis"]["model_auc"], 0.90)
        self.assertLessEqual(dash["kpis"]["model_auc"], 1.0)
        self.assertEqual(len(dash["hourly_series"]), 24)

    def test_full_crud_and_review_flow(self) -> None:
        # Dry-run score
        payload = {
            "customer_id": "CUST-101",
            "amount": 165000,
            "merchant": "=FormulaTrap Watch Co",
            "mcc": "electronics_luxury",
            "channel": "POS_SWIPE",
            "city": "London",
            "country": "GB",
            "ip_country": "GB",
            "lat": 51.5074,
            "lon": -0.1278,
            "device_id": "DEV-NEW-LON",
            "is_new_device": True,
            "is_vpn_proxy": False,
            "offset_minutes": 15,
            "local_hour": 3,
            "is_fraud_label": 1,
        }
        status, scored = self._request("POST", "/api/score", payload)
        self.assertEqual(status, 200)
        self.assertGreaterEqual(scored["risk_score"], 75)
        self.assertEqual(scored["risk_tier"], "BLOCK")

        # Create transaction
        status, created = self._request("POST", "/api/transactions", payload)
        self.assertEqual(status, 201)
        tx_id = created["transaction"]["id"]

        # Read single
        status, fetched = self._request("GET", f"/api/transactions/{tx_id}")
        self.assertEqual(status, 200)
        self.assertEqual(fetched["transaction"]["id"], tx_id)

        # Review (BLOCK -> APPROVE override)
        status, reviewed = self._request(
            "POST", f"/api/transactions/{tx_id}/review", {"action": "APPROVE", "notes": "Verified by phone OTP"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(reviewed["transaction"]["review_status"], "APPROVED")
        self.assertEqual(reviewed["transaction"]["is_fraud_label"], 0)

        # CSV export escapes formula injection
        status, csv_text = self._request("GET", "/api/export/csv")
        self.assertEqual(status, 200)
        self.assertIn("'=FormulaTrap Watch Co", csv_text)

        # Delete transaction
        status, deleted = self._request("DELETE", f"/api/transactions/{tx_id}")
        self.assertEqual(status, 200)
        self.assertTrue(deleted["deleted"])

        status, _missing = self._request("GET", f"/api/transactions/{tx_id}")
        self.assertEqual(status, 404)

    def test_evaluate_endpoint_and_static_security(self) -> None:
        status, ev = self._request("GET", "/api/evaluate?threshold=45&friction=500")
        self.assertEqual(status, 200)
        self.assertEqual(ev["threshold"], 45.0)
        self.assertEqual(ev["financial"]["avg_fp_friction_inr"], 500.0)
        self.assertGreaterEqual(ev["metrics"]["auc"], 0.0)
        self.assertLessEqual(ev["metrics"]["auc"], 1.0)
        self.assertEqual(len(ev["histogram"]), 10)

        # Customers endpoint
        status, custs = self._request("GET", "/api/customers")
        self.assertEqual(status, 200)
        self.assertEqual(len(custs["customers"]), 8)

        # Index HTML serves offline cleanly
        status, html = self._request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("FinShield", html)
        self.assertNotIn("https://cdn", html.lower())

        # Path traversal blocked
        status, _trav = self._request("GET", "/../app/server.py")
        self.assertIn(status, (403, 404))

        # Validation error returns 400
        status, _bad = self._request("POST", "/api/transactions", {"customer_id": "BAD", "amount": -5})
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main()
