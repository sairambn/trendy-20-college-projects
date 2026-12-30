"""Unit and live HTTP integration tests for CyberAudit OWASP."""
import json, threading, unittest, urllib.request
from app import engine, server

class CyberAuditTests(unittest.TestCase):
    def test_sast_entropy_and_cvss(self):
        r = engine.scan_code('cursor.execute(f"SELECT {u}")\nhashlib.md5(x)\neval(y)\nKEY = "Ab9Cd8Ef7Gh6Ij5Kl4Mn3Op2"')
        self.assertGreaterEqual(r["finding_count"], 4)
        c = engine.cvss31_score()
        self.assertGreaterEqual(c["base_score"], 9.0)
        self.assertEqual(c["severity"], "CRITICAL")
    def test_http_api(self):
        srv = server.create_server("127.0.0.1", 0)
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            self.assertEqual(json.loads(op.open(f"http://127.0.0.1:{port}/api/health").read())["status"], "ok")
            req = urllib.request.Request(f"http://127.0.0.1:{port}/api/scan", data=json.dumps({"code":"os.system('ls')"}).encode(), headers={"Content-Type":"application/json"}, method="POST")
            scan = json.loads(op.open(req).read())
            self.assertGreaterEqual(scan["finding_count"], 1)
            req2 = urllib.request.Request(f"http://127.0.0.1:{port}/api/cvss", data=json.dumps({"av":0.55,"ac":0.44,"pr":0.62,"ui":0.85,"c":0.22,"i":0.22,"a":0.22}).encode(), headers={"Content-Type":"application/json"}, method="POST")
            cv = json.loads(op.open(req2).read())
            self.assertLess(cv["base_score"], 7.0)
        finally:
            srv.shutdown(); srv.server_close()

if __name__ == "__main__": unittest.main()
