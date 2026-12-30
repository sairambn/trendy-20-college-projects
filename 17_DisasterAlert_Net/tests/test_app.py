"""Unit and live HTTP integration tests for DisasterAlert Net."""
import json, threading, unittest, urllib.request
from app import engine, server

class DisasterAlertTests(unittest.TestCase):
    def test_dijkstra_and_risk_levels(self):
        r = engine.dijkstra_safe_route("Z1", "Z10", "flood")
        self.assertEqual((r["path"][0], r["path"][-1]), ("Z1", "Z10"))
        self.assertEqual(engine.hazard_risk_score(180, 90, 130, 5.5)["level"], "RED_EVACUATE")
        self.assertEqual(engine.hazard_risk_score(5, 10, 15, 1.0)["level"], "GREEN_NORMAL")
    def test_http_api(self):
        srv = server.create_server("127.0.0.1", 0)
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            self.assertEqual(json.loads(op.open(f"http://127.0.0.1:{port}/api/health").read())["status"], "ok")
            nodes = json.loads(op.open(f"http://127.0.0.1:{port}/api/nodes").read())
            self.assertEqual(len(nodes["nodes"]), 10)
            req = urllib.request.Request(f"http://127.0.0.1:{port}/api/route", data=json.dumps({"start":"Z1","goal":"Z10","avoid":"cyclone"}).encode(), headers={"Content-Type":"application/json"}, method="POST")
            rt = json.loads(op.open(req).read())
            self.assertEqual(rt["path"][-1], "Z10")
        finally:
            srv.shutdown(); srv.server_close()

if __name__ == "__main__": unittest.main()
