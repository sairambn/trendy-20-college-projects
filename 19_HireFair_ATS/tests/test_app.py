"""Unit and live HTTP integration tests for HireFair ATS."""
import json, threading, unittest, urllib.request
from app import engine, server

class HireFairTests(unittest.TestCase):
    def test_bias_and_four_fifths_rule(self):
        j = engine.audit_jd("Looking for a coding ninja rockstar with aggressive drive")
        self.assertGreaterEqual(j["flag_count"], 3)
        bad = engine.disparate_impact_audit([{"group":"A","applicants":100,"selected":50},{"group":"B","applicants":100,"selected":20}])
        self.assertFalse(bad["passes_four_fifths"])
        good = engine.disparate_impact_audit([{"group":"A","applicants":100,"selected":40},{"group":"B","applicants":100,"selected":36}])
        self.assertTrue(good["passes_four_fifths"])
    def test_http_api(self):
        srv = server.create_server("127.0.0.1", 0)
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            self.assertEqual(json.loads(op.open(f"http://127.0.0.1:{port}/api/health").read())["status"], "ok")
            req = urllib.request.Request(f"http://127.0.0.1:{port}/api/fairness", data=json.dumps({"groups":[{"group":"A","applicants":100,"selected":40},{"group":"B","applicants":100,"selected":35}]}).encode(), headers={"Content-Type":"application/json"}, method="POST")
            res = json.loads(op.open(req).read())
            self.assertTrue(res["passes_four_fifths"])
        finally:
            srv.shutdown(); srv.server_close()

if __name__ == "__main__": unittest.main()
