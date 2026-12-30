"""Unit and live HTTP integration tests for FoodGuard Fresh."""
import json, threading, unittest, urllib.request
from app import engine, server

class FoodGuardTests(unittest.TestCase):
    def test_q10_and_menu_engineering(self):
        cold = engine.predict_shelf_life("Fresh Milk", 4, 24)
        warm = engine.predict_shelf_life("Fresh Milk", 16, 24)
        self.assertGreater(cold["remaining_hours"], warm["remaining_hours"])
        m = engine.menu_engineering()
        self.assertEqual(len(m["dishes"]), 6)
        self.assertTrue(all(d["quadrant"] in ("STAR","PUZZLE","PLOWHORSE","DOG") for d in m["dishes"]))
    def test_http_api(self):
        srv = server.create_server("127.0.0.1", 0)
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            self.assertEqual(json.loads(op.open(f"http://127.0.0.1:{port}/api/health").read())["status"], "ok")
            items = json.loads(op.open(f"http://127.0.0.1:{port}/api/items").read())
            self.assertGreaterEqual(len(items["items"]), 5)
            req = urllib.request.Request(f"http://127.0.0.1:{port}/api/predict", data=json.dumps({"item":"Chicken Fillet","temp_c":12,"hours":24,"humidity":85}).encode(), headers={"Content-Type":"application/json"}, method="POST")
            pr = json.loads(op.open(req).read())
            self.assertGreater(pr["acceleration_factor"], 1.0)
        finally:
            srv.shutdown(); srv.server_close()

if __name__ == "__main__": unittest.main()
