"""Unit and live HTTP integration tests for DisasterAlert Net."""
import json, os, tempfile, threading, unittest, urllib.request
from app import db, engine, server
class DisasterAlertTests(unittest.TestCase):
    def setUp(self): self.tmp=tempfile.TemporaryDirectory(); self.dbp=os.path.join(self.tmp.name,"d.db"); db.init_db(self.dbp)
    def tearDown(self): self.tmp.cleanup()
    def test_dijkstra_and_risk_levels(self):
        r=engine.dijkstra_safe_route("Z1","Z10","flood")
        self.assertEqual((r["path"][0],r["path"][-1]),("Z1","Z10"))
        self.assertEqual(engine.hazard_risk_score(180,90,130,5.5)["level"],"RED_EVACUATE")
    def test_http_crud_and_csv(self):
        srv=server.create_server("127.0.0.1",0,self.dbp); port=srv.server_address[1]
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        try:
            op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            self.assertEqual(len(json.loads(op.open(f"http://127.0.0.1:{port}/api/alerts").read())["alerts"]),5)
            req=urllib.request.Request(f"http://127.0.0.1:{port}/api/alerts",data=json.dumps({"title":"Drill","avoid":"quake"}).encode(),headers={"Content-Type":"application/json"},method="POST")
            saved=json.loads(op.open(req).read())
            self.assertIn("route_path",op.open(f"http://127.0.0.1:{port}/api/export/csv").read().decode())
            self.assertTrue(json.loads(op.open(urllib.request.Request(f"http://127.0.0.1:{port}/api/alerts/{saved['id']}",method="DELETE")).read())["deleted"])
        finally: srv.shutdown(); srv.server_close()
if __name__=="__main__": unittest.main()
