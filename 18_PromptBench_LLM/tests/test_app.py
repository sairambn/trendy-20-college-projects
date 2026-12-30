"""Unit and live HTTP integration tests for PromptBench LLM."""
import json, threading, unittest, urllib.request
from app import engine, server

class PromptBenchTests(unittest.TestCase):
    def test_grounded_vs_hallucinated(self):
        good = engine.evaluate_response("q", "Chennai solar microgrid 22% IRR", "Chennai solar microgrid 22% IRR", "Chennai solar microgrid 22% IRR")
        bad = engine.evaluate_response("q", "Chennai solar microgrid", "Mars colony launched rockets purple", "Chennai solar microgrid")
        self.assertGreater(good["rubric_score"], bad["rubric_score"])
        self.assertLess(good["hallucination_risk_pct"], bad["hallucination_risk_pct"])
    def test_http_api(self):
        srv = server.create_server("127.0.0.1", 0)
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            self.assertEqual(json.loads(op.open(f"http://127.0.0.1:{port}/api/health").read())["status"], "ok")
            req = urllib.request.Request(f"http://127.0.0.1:{port}/api/evaluate", data=json.dumps({"prompt":"Summarize","context":"Solar IRR 22%","response":"Solar IRR is 22%","expected":"Solar IRR 22%"}).encode(), headers={"Content-Type":"application/json"}, method="POST")
            ev = json.loads(op.open(req).read())
            self.assertGreater(ev["rubric_score"], 50)
            self.assertEqual(len(ev["costs"]), 3)
        finally:
            srv.shutdown(); srv.server_close()

if __name__ == "__main__": unittest.main()
