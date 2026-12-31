"""Unit and live HTTP integration tests for PromptBench LLM."""
import json, os, tempfile, threading, unittest, urllib.request
from app import db, engine, server
class PromptBenchTests(unittest.TestCase):
    def setUp(self): self.tmp=tempfile.TemporaryDirectory(); self.dbp=os.path.join(self.tmp.name,"p.db"); db.init_db(self.dbp)
    def tearDown(self): self.tmp.cleanup()
    def test_grounded_vs_hallucinated(self):
        good=engine.evaluate_response("q","Chennai solar microgrid 22% IRR","Chennai solar microgrid 22% IRR","Chennai solar microgrid 22% IRR")
        bad=engine.evaluate_response("q","Chennai solar microgrid","Mars colony launched rockets purple","Chennai solar microgrid")
        self.assertGreater(good["rubric_score"],bad["rubric_score"])
    def test_http_crud_and_csv(self):
        srv=server.create_server("127.0.0.1",0,self.dbp); port=srv.server_address[1]
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        try:
            op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            self.assertEqual(len(json.loads(op.open(f"http://127.0.0.1:{port}/api/evaluations").read())["evaluations"]),5)
            req=urllib.request.Request(f"http://127.0.0.1:{port}/api/evaluations",data=json.dumps({"name":"T","prompt":"q","context":"a b","response":"a b","expected":"a b"}).encode(),headers={"Content-Type":"application/json"},method="POST")
            saved=json.loads(op.open(req).read())
            self.assertIn("rubric_score",op.open(f"http://127.0.0.1:{port}/api/export/csv").read().decode())
            self.assertTrue(json.loads(op.open(urllib.request.Request(f"http://127.0.0.1:{port}/api/evaluations/{saved['id']}",method="DELETE")).read())["deleted"])
        finally: srv.shutdown(); srv.server_close()
if __name__=="__main__": unittest.main()
