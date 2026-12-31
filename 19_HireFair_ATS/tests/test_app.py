"""Unit and live HTTP integration tests for HireFair ATS."""
import json, os, tempfile, threading, unittest, urllib.request
from app import db, engine, server
class HireFairTests(unittest.TestCase):
    def setUp(self): self.tmp=tempfile.TemporaryDirectory(); self.dbp=os.path.join(self.tmp.name,"h.db"); db.init_db(self.dbp)
    def tearDown(self): self.tmp.cleanup()
    def test_bias_and_four_fifths_rule(self):
        self.assertGreaterEqual(engine.audit_jd("coding ninja rockstar aggressive")["flag_count"],3)
        self.assertFalse(engine.disparate_impact_audit([{"group":"A","applicants":100,"selected":50},{"group":"B","applicants":100,"selected":20}])["passes_four_fifths"])
    def test_http_crud_and_csv(self):
        srv=server.create_server("127.0.0.1",0,self.dbp); port=srv.server_address[1]
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        try:
            op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            self.assertEqual(len(json.loads(op.open(f"http://127.0.0.1:{port}/api/audits").read())["audits"]),5)
            req=urllib.request.Request(f"http://127.0.0.1:{port}/api/audits",data=json.dumps({"drive_name":"Test","groups":[{"group":"A","applicants":100,"selected":40},{"group":"B","applicants":100,"selected":36}],"jd_text":"Inclusive role"}).encode(),headers={"Content-Type":"application/json"},method="POST")
            saved=json.loads(op.open(req).read())
            self.assertIn("di_ratio",op.open(f"http://127.0.0.1:{port}/api/export/csv").read().decode())
            self.assertTrue(json.loads(op.open(urllib.request.Request(f"http://127.0.0.1:{port}/api/audits/{saved['id']}",method="DELETE")).read())["deleted"])
        finally: srv.shutdown(); srv.server_close()
if __name__=="__main__": unittest.main()
