"""Unit and live HTTP integration tests for CyberAudit OWASP."""
import json, os, tempfile, threading, unittest, urllib.request
from app import db, engine, server

class CyberAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dbp = os.path.join(self.tmp.name, "ca.db")
        db.init_db(self.dbp)
    def tearDown(self): self.tmp.cleanup()
    def test_sast_entropy_and_cvss(self):
        r = engine.scan_code('cursor.execute(f"SELECT {u}")\nhashlib.md5(x)\neval(y)\nKEY = "Ab9Cd8Ef7Gh6Ij5Kl4Mn3Op2"')
        self.assertGreaterEqual(r["finding_count"], 4)
        c = engine.cvss31_score()
        self.assertGreaterEqual(c["base_score"], 9.0)
    def test_http_crud_and_csv(self):
        srv = server.create_server("127.0.0.1", 0, self.dbp)
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            self.assertEqual(json.loads(op.open(f"http://127.0.0.1:{port}/api/health").read())["status"], "ok")
            scans = json.loads(op.open(f"http://127.0.0.1:{port}/api/scans").read())["scans"]
            self.assertGreaterEqual(len(scans), 5)
            req = urllib.request.Request(f"http://127.0.0.1:{port}/api/scans", data=json.dumps({"label":"Test","code":"eval(x)"}).encode(), headers={"Content-Type":"application/json"}, method="POST")
            saved = json.loads(op.open(req).read())
            self.assertGreaterEqual(saved["finding_count"], 1)
            csv_txt = op.open(f"http://127.0.0.1:{port}/api/export/csv").read().decode()
            self.assertIn("security_score", csv_txt)
            req_d = urllib.request.Request(f"http://127.0.0.1:{port}/api/scans/{saved['id']}", method="DELETE")
            self.assertTrue(json.loads(op.open(req_d).read())["deleted"])
        finally:
            srv.shutdown(); srv.server_close()

if __name__ == "__main__": unittest.main()
