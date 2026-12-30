"""Comprehensive unit & integration test suite for AgriSense SmartFarm."""

from __future__ import annotations

import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from app.db import (
    create_plot,
    delete_plot,
    get_dashboard_summary,
    get_plot,
    init_db,
    list_market_prices,
    list_plots,
    update_plot,
)
from app.engine import (
    ACRE_MM_TO_LITERS,
    CROP_PROFILES,
    FEATURES,
    FERTILIZER_SPECS,
    calculate_fertilizer,
    calculate_irrigation,
    recommend_crops,
    simulate_yield_profit,
    triage_disease,
)
from app.server import create_server


class TestAgriSenseEngine(unittest.TestCase):
    def test_gnb_probabilities_sum_to_one(self) -> None:
        soil = {"N": 75, "P": 48, "K": 42, "temperature": 25.0, "humidity": 78, "ph": 6.5, "rainfall": 145}
        res = recommend_crops(soil, top_k=5)
        self.assertEqual(res["total_classes"], 16)
        self.assertEqual(len(res["recommendations"]), 5)
        prob_sum = sum(res["all_probabilities"].values())
        self.assertAlmostEqual(prob_sum, 1.0, places=5)
        self.assertAlmostEqual(res["probability_sum"], 1.0, places=5)
        # Verify strictly descending order
        probs = [r["probability"] for r in res["recommendations"]]
        self.assertEqual(probs, sorted(probs, reverse=True))

    def test_gnb_accuracy_on_all_crop_centroids(self) -> None:
        correct = 0
        for crop in CROP_PROFILES:
            centroid = {feat: crop["stats"][feat][0] for feat in FEATURES}
            res = recommend_crops(centroid, top_k=1)
            top = res["recommendations"][0]
            if top["crop_id"] == crop["id"]:
                correct += 1
            self.assertGreater(top["confidence_pct"], 50.0, f"Low confidence on centroid for {crop['name']}")
        accuracy = correct / len(CROP_PROFILES)
        self.assertEqual(accuracy, 1.0, f"Expected 100% centroid accuracy, got {accuracy:.2%}")

    def test_gnb_extreme_inputs_numerical_stability(self) -> None:
        extreme = {"N": 220, "P": 0, "K": 220, "temperature": 45, "humidity": 10, "ph": 9.5, "rainfall": 300}
        res = recommend_crops(extreme, top_k=5)
        self.assertAlmostEqual(sum(res["all_probabilities"].values()), 1.0, places=5)
        self.assertTrue(all(0.0 <= p <= 1.0 for p in res["all_probabilities"].values()))

    def test_fertilizer_solver_dap_nitrogen_credit_math(self) -> None:
        # Rice optimum: N=80, P=48, K=40. Current: N=40, P=25, K=10 -> Deficits: N=40, P=23, K=30
        res = calculate_fertilizer("rice", n_current=40, p_current=25, k_current=10, area=1.0, area_unit="ha")
        expected_dap_kg = 23.0 / 0.46  # 50.0 kg/ha
        expected_n_credit = expected_dap_kg * 0.18  # 9.0 kg/ha
        expected_rem_n = 40.0 - expected_n_credit  # 31.0 kg/ha
        expected_urea_kg = expected_rem_n / 0.46
        expected_mop_kg = 30.0 / 0.60  # 50.0 kg/ha

        self.assertAlmostEqual(res["dosage"]["DAP"]["kg_per_ha"], expected_dap_kg, places=2)
        self.assertAlmostEqual(res["n_credit_from_dap_kg_ha"], expected_n_credit, places=2)
        self.assertAlmostEqual(res["remaining_n_for_urea_kg_ha"], expected_rem_n, places=2)
        self.assertAlmostEqual(res["dosage"]["UREA"]["kg_per_ha"], expected_urea_kg, places=2)
        self.assertAlmostEqual(res["dosage"]["MOP"]["kg_per_ha"], expected_mop_kg, places=2)

        # Verify cost calculation matches bag prices
        dap_cost = (expected_dap_kg / FERTILIZER_SPECS["DAP"]["bag_kg"]) * FERTILIZER_SPECS["DAP"]["bag_price_inr"]
        urea_cost = (expected_urea_kg / FERTILIZER_SPECS["UREA"]["bag_kg"]) * FERTILIZER_SPECS["UREA"]["bag_price_inr"]
        mop_cost = (expected_mop_kg / FERTILIZER_SPECS["MOP"]["bag_kg"]) * FERTILIZER_SPECS["MOP"]["bag_price_inr"]
        self.assertAlmostEqual(res["total_cost_per_ha_inr"], dap_cost + urea_cost + mop_cost, places=1)

    def test_fertilizer_surplus_yields_zero_bags(self) -> None:
        res = calculate_fertilizer("rice", n_current=200, p_current=120, k_current=120, area=2.0, area_unit="acre")
        self.assertEqual(res["dosage"]["DAP"]["bags_to_buy"], 0)
        self.assertEqual(res["dosage"]["UREA"]["bags_to_buy"], 0)
        self.assertEqual(res["dosage"]["MOP"]["bags_to_buy"], 0)
        self.assertEqual(res["total_cost_for_area_inr"], 0.0)

    def test_yield_profit_liebig_limiting_factor(self) -> None:
        optimum = {"N": 80, "P": 48, "K": 40, "temperature": 24, "humidity": 82, "ph": 6.4, "rainfall": 235}
        stressed = dict(optimum, N=15)  # Severely N-limited
        opt_sim = simulate_yield_profit("rice", optimum)
        str_sim = simulate_yield_profit("rice", stressed)

        self.assertGreater(opt_sim["expected_yield_t_ha"], str_sim["expected_yield_t_ha"])
        self.assertEqual(str_sim["limiting_factor"]["feature"], "N")
        self.assertAlmostEqual(opt_sim["yield_efficiency_pct"], 100.0, places=1)
        self.assertGreater(opt_sim["economics_per_ha"]["net_profit_inr"], str_sim["economics_per_ha"]["net_profit_inr"])

    def test_irrigation_hargreaves_et0_and_volume(self) -> None:
        res = calculate_irrigation(
            temp_min=20, temp_max=34, humidity=55, rainfall_daily_mm=0.0,
            crop_name="rice", stage="mid", latitude_deg=18.5, day_of_year=165, area_acres=2.0,
        )
        self.assertGreater(res["et0_mm_day"], 2.0)
        self.assertLess(res["et0_mm_day"], 12.0)
        self.assertAlmostEqual(res["etc_mm_day"], round(res["et0_mm_day"] * 1.20, 2), delta=0.05)
        expected_l_acre = res["net_irrigation_mm_day"] * ACRE_MM_TO_LITERS
        self.assertAlmostEqual(res["liters_per_acre_day"], expected_l_acre, delta=60.0)
        self.assertEqual(len(res["seven_day_schedule"]), 7)

        # Heavy rainfall should eliminate irrigation demand
        rainy = calculate_irrigation(
            temp_min=20, temp_max=26, humidity=90, rainfall_daily_mm=20.0,
            crop_name="rice", stage="initial",
        )
        self.assertEqual(rainy["net_irrigation_mm_day"], 0.0)

    def test_disease_triage_ranking(self) -> None:
        res = triage_disease("rice", ["spots", "blight"], humidity=85, temperature=25)
        self.assertGreaterEqual(len(res["matches"]), 1)
        top = res["matches"][0]
        self.assertIn("Rice Blast", top["name"])
        self.assertTrue(top["crop_specific"])
        self.assertTrue(top["climate_conducive"])
        self.assertTrue(top["organic_treatment"])
        self.assertTrue(top["chemical_treatment"])

        wheat_rust = triage_disease("wheat", ["rust", "yellowing"], humidity=65, temperature=16)
        self.assertIn("Rust", wheat_rust["matches"][0]["name"])

        with self.assertRaises(ValueError):
            triage_disease("rice", [])


class TestAgriSenseDatabase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / "test_agrisense.db"
        init_db(self.db_path)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_seeding_is_idempotent(self) -> None:
        plots = list_plots(self.db_path)
        self.assertEqual(len(plots), 10)
        prices = list_market_prices(self.db_path)
        self.assertEqual(len(prices), 16)
        # Re-initializing must not duplicate rows
        init_db(self.db_path)
        self.assertEqual(len(list_plots(self.db_path)), 10)
        self.assertEqual(len(list_market_prices(self.db_path)), 16)

    def test_plot_crud_lifecycle(self) -> None:
        created = create_plot(
            {
                "plot_name": "Unit Test Paddy Plot",
                "farmer_name": "Test Farmer",
                "region": "Kaveri Basin",
                "soil_type": "Alluvial",
                "area_acres": 3.2,
                "N": 80, "P": 48, "K": 40,
                "temperature": 24, "humidity": 82, "ph": 6.4, "rainfall": 235,
            },
            self.db_path,
        )
        self.assertEqual(created["recommended_crop"], "Rice")
        fetched = get_plot(created["id"], self.db_path)
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched["plot_name"], "Unit Test Paddy Plot")  # type: ignore[index]

        # Shift soil to cotton optimum and verify AI crop updates automatically
        updated = update_plot(
            created["id"],
            {"N": 118, "P": 46, "K": 20, "temperature": 26.5, "humidity": 76, "ph": 7.1, "rainfall": 80},
            self.db_path,
        )
        self.assertIsNotNone(updated)
        self.assertEqual(updated["recommended_crop"], "Cotton")  # type: ignore[index]

        self.assertTrue(delete_plot(created["id"], self.db_path))
        self.assertIsNone(get_plot(created["id"], self.db_path))
        self.assertFalse(delete_plot(999999, self.db_path))

    def test_dashboard_summary(self) -> None:
        summary = get_dashboard_summary(self.db_path)
        self.assertEqual(summary["kpis"]["total_plots"], 10)
        self.assertEqual(summary["kpis"]["crop_catalog_count"], 16)
        self.assertGreater(len(summary["irrigation_logs"]), 0)
        self.assertEqual(len(summary["market_prices"]), 16)


class TestAgriSenseHTTPAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        os.environ["AGRISENSE_QUIET_LOGS"] = "1"
        cls._tmp = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls._tmp.name) / "api_agrisense.db"
        cls.server = create_server(host="127.0.0.1", port=0, db_path=cls.db_path)
        cls.port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls._tmp.cleanup()

    def _req(self, method: str, path: str, body: dict | None = None) -> tuple[int, dict | str, dict]:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(
            self.base_url + path,
            data=data,
            method=method,
            headers={"Content-Type": "application/json"} if body is not None else {},
        )
        try:
            with self.opener.open(req, timeout=5) as resp:
                raw = resp.read().decode("utf-8")
                headers = dict(resp.headers.items())
                ctype = headers.get("Content-Type", "")
                parsed = json.loads(raw) if "application/json" in ctype else raw
                return resp.status, parsed, headers
        except urllib.error.HTTPError as err:
            raw = err.read().decode("utf-8")
            parsed = json.loads(raw) if raw.startswith("{") else raw
            return err.code, parsed, dict(err.headers.items())

    def test_health_and_metadata_endpoints(self) -> None:
        status, data, headers = self._req("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "ok")  # type: ignore[index]
        self.assertEqual(headers.get("X-Content-Type-Options"), "nosniff")

        status, crops, _ = self._req("GET", "/api/crops")
        self.assertEqual(status, 200)
        self.assertEqual(len(crops["crops"]), 16)  # type: ignore[index]
        self.assertGreaterEqual(len(crops["presets"]), 3)  # type: ignore[index]

        status, dash, _ = self._req("GET", "/api/dashboard")
        self.assertEqual(status, 200)
        self.assertEqual(dash["kpis"]["total_plots"], 10)  # type: ignore[index]

    def test_ml_and_agronomy_post_endpoints(self) -> None:
        status, rec, _ = self._req(
            "POST", "/api/recommend",
            {"N": 95, "P": 52, "K": 45, "temperature": 16.5, "humidity": 52, "ph": 6.8, "rainfall": 75},
        )
        self.assertEqual(status, 200)
        self.assertEqual(rec["recommendations"][0]["crop_id"], "wheat")  # type: ignore[index]

        status, fert, _ = self._req(
            "POST", "/api/fertilizer",
            {"crop": "cotton", "N": 50, "P": 20, "K": 10, "area": 2, "area_unit": "acre"},
        )
        self.assertEqual(status, 200)
        self.assertGreater(fert["total_cost_for_area_inr"], 0)  # type: ignore[index]

        status, irr, _ = self._req(
            "POST", "/api/irrigation",
            {"crop": "tomato", "stage": "mid", "temp_min": 18, "temp_max": 30, "humidity": 55, "rainfall": 0, "save_log": True},
        )
        self.assertEqual(status, 200)
        self.assertIn("saved_log", irr)  # type: ignore[operator]

        status, dis, _ = self._req(
            "POST", "/api/disease",
            {"crop": "potato", "symptoms": ["blight", "rot", "spots"], "humidity": 85, "temperature": 17},
        )
        self.assertEqual(status, 200)
        self.assertIn("Late Blight", dis["matches"][0]["name"])  # type: ignore[index]

    def test_plots_rest_crud_and_csv_export(self) -> None:
        status, created, _ = self._req(
            "POST", "/api/plots",
            {
                "plot_name": "API Plot Test",
                "farmer_name": "Anitha",
                "region": "Erode",
                "area_acres": 2.0,
                "N": 102, "P": 82, "K": 52,
                "temperature": 27.4, "humidity": 81, "ph": 6.5, "rainfall": 108,
            },
        )
        self.assertEqual(status, 201)
        pid = created["id"]  # type: ignore[index]
        self.assertEqual(created["recommended_crop"], "Banana")  # type: ignore[index]

        status, fetched, _ = self._req("GET", f"/api/plots/{pid}")
        self.assertEqual(status, 200)
        self.assertEqual(fetched["farmer_name"], "Anitha")  # type: ignore[index]

        status, updated, _ = self._req("PUT", f"/api/plots/{pid}", {"farmer_name": "Anitha K."})
        self.assertEqual(status, 200)
        self.assertEqual(updated["farmer_name"], "Anitha K.")  # type: ignore[index]

        status, csv_text, headers = self._req("GET", "/api/export/csv")
        self.assertEqual(status, 200)
        self.assertIn("text/csv", headers.get("Content-Type", ""))
        self.assertIn("API Plot Test", csv_text)

        status, deleted, _ = self._req("DELETE", f"/api/plots/{pid}")
        self.assertEqual(status, 200)
        self.assertTrue(deleted["deleted"])  # type: ignore[index]

        status, _, _ = self._req("GET", f"/api/plots/{pid}")
        self.assertEqual(status, 404)

    def test_static_serving_and_error_handling(self) -> None:
        status, html, _ = self._req("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("AgriSense SmartFarm", html)

        status, _, _ = self._req("GET", "/api/nonexistent")
        self.assertEqual(status, 404)

        status, _, _ = self._req("POST", "/api/disease", {"crop": "rice", "symptoms": []})
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main()
