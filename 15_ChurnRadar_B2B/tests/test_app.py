"""Unit and live HTTP integration tests for ChurnRadar B2B."""
import json, os, tempfile, threading, unittest, urllib.request
from app import db, engine, server

class ChurnRadarTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dbp = os.path.join(self.tmp.name, "cr.db")
        db.init_db(self.dbp)
    def tearDown(self): self.tmp.cleanup()
    def test_risk_ordering_and_metrics(self):
        hi = engine.score_account({"usage_drop_pct":70,"support_tickets_30d":6,"nps":2,"days_since_login":25,"failed_payments":1,"mrr_inr":50000})
        lo = engine.score_account({"usage_drop_pct":2,"support_tickets_30d":0,"nps":10,"days_since_login":1,"failed_payments":0,"mrr_inr":50000})
        self.assertGreater(hi["churn_prob_pct"], lo["churn_prob_pct"])
        self.assertEqual(hi["tier"], "CRITICAL")
        self.assertEqual(lo["tier"], "HEALTHY")
    def test_http_api(self):
        srv = server.create_server("127.0.0.1", 0, self.dbp)
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            self.assertEqual(json.loads(op.open(f"http://127.0.0.1:{port}/api/health").read())["status"], "ok")
            dash = json.loads(op.open(f"http://127.0.0.1:{port}/api/dashboard").read())
            self.assertGreaterEqual(len(dash["accounts"]), 6)
            self.assertGreater(dash["arr_inr"], 0)
        finally:
            srv.shutdown(); srv.server_close()

if __name__ == "__main__": unittest.main()
