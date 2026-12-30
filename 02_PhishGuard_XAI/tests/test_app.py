"""Comprehensive unittest suite for PhishGuard XAI."""

from __future__ import annotations

import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener

from app import engine
from app.db import PhishGuardDB
from app.server import create_server


class TestEngineAlgorithms(unittest.TestCase):
    def test_shannon_entropy(self) -> None:
        self.assertEqual(engine.shannon_entropy(""), 0.0)
        self.assertEqual(engine.shannon_entropy("aaaaaa"), 0.0)
        self.assertAlmostEqual(engine.shannon_entropy("ab"), 1.0, places=3)
        dga = engine.shannon_entropy("x9k2m7q4z1w8v3b5")
        normal = engine.shannon_entropy("google")
        self.assertGreater(dga, 3.8)
        self.assertLess(normal, dga)

    def test_levenshtein_distance(self) -> None:
        self.assertEqual(engine.levenshtein_distance("paypal", "paypal"), 0)
        self.assertEqual(engine.levenshtein_distance("paypa", "paypal"), 1)
        self.assertEqual(engine.levenshtein_distance("goggle", "google"), 1)
        self.assertEqual(engine.levenshtein_distance("amazon", "arnazon"), 2)
        self.assertEqual(engine.levenshtein_distance("", "abc"), 3)

    def test_cyrillic_homograph_detection(self) -> None:
        # Cyrillic 'а' (U+0430) inside PayPal
        url = "https://p\u0430yp\u0430l.com/signin/verify"
        res = engine.analyze_url(url)
        self.assertTrue(res["homograph"]["homograph_detected"])
        self.assertTrue(res["homograph"]["mixed_scripts"])
        self.assertEqual(res["homograph"]["matched_brand"], "paypal")
        self.assertGreaterEqual(res["risk_score"], 75)
        self.assertEqual(res["verdict"], "Critical")
        mitre_ids = {t["id"] for t in res["mitre_tags"]}
        self.assertIn("T1036.005", mitre_ids)
        self.assertIn("T1566.002", mitre_ids)

    def test_punycode_homograph_detection(self) -> None:
        url = "https://xn--pple-43d.com/icloud/unlock"
        res = engine.analyze_url(url)
        self.assertTrue(res["features"]["uses_punycode"])
        self.assertTrue(res["homograph"]["homograph_detected"])
        self.assertEqual(res["homograph"]["matched_brand"], "apple")
        self.assertGreaterEqual(res["risk_score"], 70)

    def test_typosquat_and_risky_tld(self) -> None:
        url = "http://paypa1-secure.xyz/login/update"
        res = engine.analyze_url(url)
        self.assertEqual(res["features"]["matched_brand"], "paypal")
        self.assertTrue(res["features"]["has_risky_tld"])
        self.assertGreaterEqual(res["risk_score"], 50)
        self.assertIn(res["verdict"], ("Phishing", "Critical"))

    def test_structural_url_features(self) -> None:
        url = "http://198.51.100.42:8080/login@paypal.com//redir?u=%68%74%74%70&a=1&b=2&c=3"
        res = engine.analyze_url(url)
        f = res["features"]
        self.assertTrue(f["has_ip_host"])
        self.assertTrue(f["has_non_standard_port"])
        self.assertTrue(f["has_at_symbol"])
        self.assertTrue(f["has_double_slash_redirect"])
        self.assertGreater(f["percent_encoding_ratio"], 0.05)
        self.assertGreaterEqual(res["risk_score"], 75)

    def test_shortener_and_legit_domains(self) -> None:
        short_res = engine.analyze_url("https://bit.ly/3xAbCdE")
        self.assertTrue(short_res["features"]["is_shortener"])

        for legit in (
            "https://github.com/python/cpython",
            "https://www.google.com/search?q=cybersecurity",
            "https://www.hdfcbank.com/personal/ways-to-bank",
            "https://www.paypal.com/signin",
        ):
            res = engine.analyze_url(legit)
            self.assertEqual(res["verdict"], "Safe", f"False positive on {legit}: {res['risk_score']}")
            self.assertLess(res["risk_score"], 25)

    def test_email_spoofing_and_smishing(self) -> None:
        phish = engine.analyze_email(
            sender="PayPal Security <alerts@paypa1-support.xyz>",
            reply_to="harvest@bounce-mail.top",
            subject="Final Warning: Account Suspended",
            body=(
                "Your account will be suspended within 24 hours. Enter your password and share OTP "
                "at http://paypa1-support.xyz/verify immediately. Attachment: invoice.zip"
            ),
            channel="email",
        )
        self.assertTrue(phish["features"]["display_brand_spoof"])
        self.assertTrue(phish["features"]["reply_to_mismatch"])
        self.assertGreaterEqual(phish["features"]["urgency_hit_count"], 1)
        self.assertGreaterEqual(phish["features"]["credential_hit_count"], 1)
        self.assertIn(".zip", phish["features"]["attachment_hits"])
        self.assertGreaterEqual(len(phish["embedded_urls"]), 1)
        self.assertGreaterEqual(phish["risk_score"], 75)

        smish = engine.analyze_email(
            sender="HDFC-ALERT <notify@hdfc-kyc.click>",
            subject="Urgent KYC Update",
            body="Your account will be permanently blocked within 24 hours. Complete KYC update: http://hdfc-kyc.top/otp",
            channel="sms",
        )
        self.assertEqual(smish["scan_type"], "sms")
        self.assertIn("T1566.003", {t["id"] for t in smish["mitre_tags"]})
        self.assertGreaterEqual(smish["risk_score"], 60)

        legit = engine.analyze_email(
            sender="GitHub <noreply@github.com>",
            reply_to="noreply@github.com",
            subject="Pull request merged",
            body="Review the changes anytime at https://github.com/python/cpython/pulls.",
        )
        self.assertEqual(legit["verdict"], "Safe")

    def test_benchmark_metrics_calculation(self) -> None:
        samples = [
            {"label": "phishing", "risk_score": 88},
            {"label": "phishing", "risk_score": 72},
            {"label": "benign", "risk_score": 12},
            {"label": "benign", "risk_score": 55},  # FP at threshold 50
        ]
        m = engine.evaluate_benchmark(samples, threshold=50)
        self.assertEqual(m["confusion_matrix"], {"tp": 2, "tn": 1, "fp": 1, "fn": 0})
        self.assertAlmostEqual(m["accuracy"], 0.75, places=3)
        self.assertAlmostEqual(m["recall"], 1.0, places=3)
        self.assertAlmostEqual(m["precision"], 0.6667, places=3)
        self.assertEqual(len(m["threshold_curve"]), 5)


class TestDatabaseLayer(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db = PhishGuardDB(Path(self.tmp.name) / "test.db")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_seed_benchmark_and_accuracy(self) -> None:
        bench = self.db.list_scans(benchmark_only=True)
        self.assertEqual(len(bench), 16)
        metrics = engine.evaluate_benchmark(bench, threshold=50)
        self.assertGreaterEqual(metrics["accuracy"], 0.90)
        self.assertGreaterEqual(metrics["f1"], 0.90)

    def test_rules_crud_and_priority(self) -> None:
        created = self.db.add_rule("allow", "example-corp.org", "domain", "Partner")
        self.assertEqual(created["rule_type"], "allow")
        matched = self.db.match_rule("https://portal.example-corp.org/login", "portal.example-corp.org")
        self.assertIsNotNone(matched)
        self.assertEqual(matched["rule_type"], "allow")

        # Block rule takes priority over allow rule
        block = self.db.add_rule("block", "example-corp.org", "domain", "Compromised")
        matched2 = self.db.match_rule("https://portal.example-corp.org/login", "portal.example-corp.org")
        self.assertEqual(matched2["rule_type"], "block")

        self.assertTrue(self.db.delete_rule(block["id"]))
        self.assertTrue(self.db.delete_rule(created["id"]))
        self.assertFalse(self.db.delete_rule(999999))


class TestHTTPAPI(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.httpd, self.db = create_server(
            host="127.0.0.1",
            port=0,
            db_path=Path(self.tmp.name) / "api_test.db",
        )
        self.port = self.httpd.server_address[1]
        self.base = f"http://127.0.0.1:{self.port}"
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(timeout=3)
        self.tmp.cleanup()

    def _req(self, path: str, method: str = "GET", payload: dict | None = None):
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        req = Request(
            self.base + path,
            data=data,
            method=method,
            headers={"Content-Type": "application/json"} if data is not None else {},
        )
        opener = build_opener(ProxyHandler({}))
        with opener.open(req, timeout=5) as resp:
            return resp.status, dict(resp.headers), resp.read().decode("utf-8")

    def test_health_and_static_headers(self) -> None:
        status, headers, body = self._req("/api/health")
        self.assertEqual(status, 200)
        parsed = json.loads(body)
        self.assertEqual(parsed["status"], "ok")
        self.assertEqual(parsed["brands_tracked"], 35)
        self.assertEqual(headers.get("X-Content-Type-Options"), "nosniff")

        status_html, _, html = self._req("/")
        self.assertEqual(status_html, 200)
        self.assertIn("PhishGuard", html)

    def test_full_api_workflow(self) -> None:
        # Dashboard
        status, _, body = self._req("/api/dashboard")
        self.assertEqual(status, 200)
        dash = json.loads(body)
        self.assertEqual(dash["kpis"]["total_scans"], 16)

        # URL scan POST
        status, _, body = self._req(
            "/api/scan/url",
            method="POST",
            payload={"url": "https://p\u0430yp\u0430l.com/verify", "note": "Unit test"},
        )
        self.assertEqual(status, 201)
        scan = json.loads(body)
        self.assertEqual(scan["verdict"], "Critical")
        scan_id = scan["id"]

        # GET scan by id
        status, _, body = self._req(f"/api/scans/{scan_id}")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["id"], scan_id)

        # Email scan POST
        status, _, body = self._req(
            "/api/scan/email",
            method="POST",
            payload={
                "channel": "sms",
                "sender": "SBI-ALERT <alerts@sbi-update.xyz>",
                "subject": "Urgent KYC",
                "body": "Account permanently blocked within 24 hours. Share OTP at http://sbi-update.xyz/login",
            },
        )
        self.assertEqual(status, 201)
        email_scan = json.loads(body)
        self.assertGreaterEqual(email_scan["risk_score"], 60)

        # Rules CRUD
        status, _, body = self._req(
            "/api/rules",
            method="POST",
            payload={"rule_type": "block", "pattern": "bad-test.xyz", "match_mode": "domain", "note": "Test"},
        )
        self.assertEqual(status, 201)
        rule_id = json.loads(body)["id"]

        status, _, body = self._req("/api/rules")
        self.assertEqual(status, 200)
        self.assertTrue(any(r["id"] == rule_id for r in json.loads(body)["rules"]))

        # Verify block rule override applies to URL scan
        status, _, body = self._req(
            "/api/scan/url",
            method="POST",
            payload={"url": "https://bad-test.xyz/home"},
        )
        self.assertEqual(status, 201)
        overridden = json.loads(body)
        self.assertGreaterEqual(overridden["risk_score"], 95)
        self.assertIsNotNone(overridden["rule_override"])

        # Delete rule & scans
        self.assertEqual(self._req(f"/api/rules/{rule_id}", method="DELETE")[0], 200)
        self.assertEqual(self._req(f"/api/scans/{scan_id}", method="DELETE")[0], 200)

        # Benchmark endpoint
        status, _, body = self._req("/api/benchmark?threshold=50")
        self.assertEqual(status, 200)
        bench = json.loads(body)
        self.assertEqual(bench["metrics"]["total"], 16)

        # CSV export endpoint
        status, headers, csv_text = self._req("/api/export/csv")
        self.assertEqual(status, 200)
        self.assertIn("text/csv", headers.get("Content-Type", ""))
        self.assertIn("Risk Score", csv_text)

    def test_bad_inputs_and_traversal(self) -> None:
        with self.assertRaises(HTTPError) as ctx:
            self._req("/api/scan/url", method="POST", payload={"url": ""})
        self.assertEqual(ctx.exception.code, 400)

        with self.assertRaises(HTTPError) as ctx2:
            self._req("/api/scans/999999")
        self.assertEqual(ctx2.exception.code, 404)

        with self.assertRaises(HTTPError) as ctx3:
            self._req("/../app/server.py")
        self.assertIn(ctx3.exception.code, (403, 404))


if __name__ == "__main__":
    unittest.main()
