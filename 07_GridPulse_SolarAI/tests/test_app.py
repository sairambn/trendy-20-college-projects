"""Tests for GridPulse SolarAI."""
import json, os, tempfile, threading, unittest, urllib.request
from app import db, engine, server

class GridPulseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp.name, "gp.db")
        db.init_db(self.db_path)
    def tearDown(self): self.tmp.cleanup()
    def test_simulate_positive_economics(self):
        r = engine.simulate_microgrid({"city": "Chennai", "monthly_kwh": 1200, "array_kw": 8, "battery_kwh": 10})
        self.assertEqual(len(r["hourly"]), 24)
        self.assertEqual(len(r["yearly"]), 25)
        self.assertGreater(r["irr_pct"], 0)
        self.assertGreater(r["co2_saved_tons_25y"], 0)
    def test_crud_and_http(self):
        srv = server.create_server("127.0.0.1", 0, self.db_path)
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            dash = json.loads(op.open(f"http://127.0.0.1:{port}/api/dashboard").read())
            self.assertGreaterEqual(dash["count"], 5)
            req = urllib.request.Request(f"http://127.0.0.1:{port}/api/quotes", data=json.dumps({"site_name": "Test Lab", "city": "Pune", "monthly_kwh": 900, "array_kw": 6}).encode(), headers={"Content-Type": "application/json"}, method="POST")
            saved = json.loads(op.open(req).read())
            self.assertTrue(db.delete_quote(saved["id"], self.db_path))
        finally:
            srv.shutdown(); srv.server_close()

if __name__ == "__main__": unittest.main()
