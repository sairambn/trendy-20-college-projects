"""Unit and live HTTP integration tests for LearnLoop SM2."""
import json, os, tempfile, threading, unittest, urllib.request
from app import db, engine, server

class LearnLoopTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dbp = os.path.join(self.tmp.name, "ll.db")
        db.init_db(self.dbp)
    def tearDown(self): self.tmp.cleanup()
    def test_sm2_bkt_and_curve(self):
        r1 = engine.sm2_update(0, 1, 2.5, 5)
        self.assertEqual((r1["reps"], r1["interval_days"]), (1, 1))
        r2 = engine.sm2_update(1, 1, r1["ease"], 4)
        self.assertEqual(r2["interval_days"], 6)
        r_fail = engine.sm2_update(3, 15, 2.5, 1)
        self.assertEqual((r_fail["reps"], r_fail["interval_days"]), (0, 1))
        self.assertGreater(engine.bkt_update(0.3, True), 0.3)
        self.assertLess(engine.bkt_update(0.7, False), 0.7)
        self.assertGreater(len(engine.forgetting_curve(10.0)), 10)
    def test_http_api(self):
        srv = server.create_server("127.0.0.1", 0, self.dbp)
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            self.assertEqual(json.loads(op.open(f"http://127.0.0.1:{port}/api/health").read())["status"], "ok")
            data = json.loads(op.open(f"http://127.0.0.1:{port}/api/cards").read())
            self.assertGreaterEqual(len(data["cards"]), 6)
            cid = data["cards"][0]["id"]
            req = urllib.request.Request(f"http://127.0.0.1:{port}/api/review", data=json.dumps({"id": cid, "quality": 5}).encode(), headers={"Content-Type":"application/json"}, method="POST")
            updated = json.loads(op.open(req).read())
            self.assertEqual(updated["reps"], 1)
        finally:
            srv.shutdown(); srv.server_close()

if __name__ == "__main__": unittest.main()
