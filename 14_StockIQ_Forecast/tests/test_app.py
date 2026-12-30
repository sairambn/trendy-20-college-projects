"""Unit and live HTTP integration tests for StockIQ Forecast."""
import json, os, tempfile, threading, unittest, urllib.request
from app import db, engine, server

class StockIQTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dbp = os.path.join(self.tmp.name, "sq.db")
        db.init_db(self.dbp)
    def tearDown(self): self.tmp.cleanup()
    def test_eoq_abc_xyz_and_smoothing(self):
        r = engine.analyze_sku({"annual_demand":1000,"order_cost_inr":500,"holding_cost_inr":50,"lead_days":7,"unit_cost_inr":100,"on_hand":5})
        self.assertAlmostEqual(r["eoq"], 141.4, places=1)
        self.assertEqual(r["status"], "REORDER_NOW")
        fc = engine.exp_smoothing_forecast([100,110,120,130], 0.4)
        self.assertEqual(len(fc["forecast"]), 4)
        self.assertGreaterEqual(len(db.list_analyzed(self.dbp)), 6)
    def test_http_api(self):
        srv = server.create_server("127.0.0.1", 0, self.dbp)
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            self.assertEqual(json.loads(op.open(f"http://127.0.0.1:{port}/api/health").read())["status"], "ok")
            skus = json.loads(op.open(f"http://127.0.0.1:{port}/api/skus").read())
            self.assertGreaterEqual(len(skus["skus"]), 6)
            req = urllib.request.Request(f"http://127.0.0.1:{port}/api/forecast", data=json.dumps({"history":[50,60,55,70],"alpha":0.4}).encode(), headers={"Content-Type":"application/json"}, method="POST")
            fc = json.loads(op.open(req).read())
            self.assertEqual(len(fc["forecast"]), 4)
        finally:
            srv.shutdown(); srv.server_close()

if __name__ == "__main__": unittest.main()
