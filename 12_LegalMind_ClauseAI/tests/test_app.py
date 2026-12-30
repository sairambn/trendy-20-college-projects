"""Unit and live HTTP integration tests for LegalMind ClauseAI."""
import json, os, tempfile, threading, unittest, urllib.request
from app import db, engine, server

class LegalMindTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dbp = os.path.join(self.tmp.name, "l.db")
        db.init_db(self.dbp)
    def tearDown(self): self.tmp.cleanup()
    def test_risk_vs_balanced_templates(self):
        hi = engine.analyze_contract("unlimited liability, automatically renew, work made for hire, shall not compete")
        self.assertGreaterEqual(hi["risk_score"], 65)
        lo = engine.analyze_contract(engine.TEMPLATES["mutual_nda"])
        self.assertLess(lo["risk_score"], 20)
    def test_http_api(self):
        srv = server.create_server("127.0.0.1", 0, self.dbp)
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            self.assertEqual(json.loads(op.open(f"http://127.0.0.1:{port}/api/health").read())["status"], "ok")
            audits = json.loads(op.open(f"http://127.0.0.1:{port}/api/audits").read())
            self.assertGreaterEqual(len(audits["audits"]), 2)
            req = urllib.request.Request(f"http://127.0.0.1:{port}/api/analyze", data=json.dumps({"text":"Vendor has unlimited liability and may terminate without cause."}).encode(), headers={"Content-Type":"application/json"}, method="POST")
            res = json.loads(op.open(req).read())
            self.assertGreaterEqual(len(res["findings"]), 2)
        finally:
            srv.shutdown(); srv.server_close()

if __name__ == "__main__": unittest.main()
