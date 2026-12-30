"""Unit and live HTTP integration tests for MedChain RxGuard."""
import json, os, tempfile, threading, unittest, urllib.request
from app import db, engine, server

class MedChainTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dbp = os.path.join(self.tmp.name, "m.db")
        db.init_db(self.dbp)
    def tearDown(self): self.tmp.cleanup()
    def test_ddi_allergy_renal_and_safe(self):
        r = engine.check_prescription(["warfarin","aspirin","amoxicillin","metformin"], ["penicillin"], 70, 25)
        self.assertEqual(r["status"], "UNSAFE")
        self.assertGreaterEqual(r["alert_count"], 3)
        safe = engine.check_prescription(["paracetamol","pantoprazole"])
        self.assertEqual(safe["status"], "SAFE")
    def test_http_api(self):
        srv = server.create_server("127.0.0.1", 0, self.dbp)
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            self.assertEqual(json.loads(op.open(f"http://127.0.0.1:{port}/api/health").read())["status"], "ok")
            rxs = json.loads(op.open(f"http://127.0.0.1:{port}/api/prescriptions").read())
            self.assertGreaterEqual(len(rxs["prescriptions"]), 4)
            req = urllib.request.Request(f"http://127.0.0.1:{port}/api/check", data=json.dumps({"drugs":["simvastatin","clarithromycin"],"age":50,"egfr":80}).encode(), headers={"Content-Type":"application/json"}, method="POST")
            chk = json.loads(op.open(req).read())
            self.assertEqual(chk["status"], "UNSAFE")
        finally:
            srv.shutdown(); srv.server_close()

if __name__ == "__main__": unittest.main()
