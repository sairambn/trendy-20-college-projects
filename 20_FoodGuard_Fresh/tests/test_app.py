"""Unit and live HTTP integration tests for FoodGuard Fresh."""
import json, os, tempfile, threading, unittest, urllib.request
from app import db, engine, server
class FoodGuardTests(unittest.TestCase):
    def setUp(self): self.tmp=tempfile.TemporaryDirectory(); self.dbp=os.path.join(self.tmp.name,"f.db"); db.init_db(self.dbp)
    def tearDown(self): self.tmp.cleanup()
    def test_q10_and_menu_engineering(self):
        cold=engine.predict_shelf_life("Fresh Milk",4,24); warm=engine.predict_shelf_life("Fresh Milk",16,24)
        self.assertGreater(cold["remaining_hours"],warm["remaining_hours"])
        self.assertEqual(len(engine.menu_engineering()["dishes"]),6)
    def test_http_crud_and_csv(self):
        srv=server.create_server("127.0.0.1",0,self.dbp); port=srv.server_address[1]
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        try:
            op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            self.assertEqual(len(json.loads(op.open(f"http://127.0.0.1:{port}/api/batches").read())["batches"]),6)
            req=urllib.request.Request(f"http://127.0.0.1:{port}/api/batches",data=json.dumps({"batch_name":"T","item":"Fresh Milk","temp_c":12,"hours":24,"humidity":85}).encode(),headers={"Content-Type":"application/json"},method="POST")
            saved=json.loads(op.open(req).read())
            self.assertIn("freshness_pct",op.open(f"http://127.0.0.1:{port}/api/export/csv").read().decode())
            self.assertTrue(json.loads(op.open(urllib.request.Request(f"http://127.0.0.1:{port}/api/batches/{saved['id']}",method="DELETE")).read())["deleted"])
        finally: srv.shutdown(); srv.server_close()
if __name__=="__main__": unittest.main()
