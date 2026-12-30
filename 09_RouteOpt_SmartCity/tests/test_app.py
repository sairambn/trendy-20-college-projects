"""Tests for RouteOpt SmartCity."""
import json, os, tempfile, threading, unittest, urllib.request
from app import db, engine, server
class RouteOptTests(unittest.TestCase):
    def setUp(self): self.tmp=tempfile.TemporaryDirectory(); self.dbp=os.path.join(self.tmp.name,"r.db"); db.init_db(self.dbp)
    def tearDown(self): self.tmp.cleanup()
    def test_two_opt_improves_or_equals_naive(self):
        d=engine.optimize_dispatch(db.list_stops(self.dbp))
        self.assertLessEqual(d["opt_km"],d["naive_km"])
        self.assertGreater(d["savings_pct"],10.0)
    def test_http(self):
        srv=server.create_server("127.0.0.1",0,self.dbp); port=srv.server_address[1]
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        try:
            op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            d=json.loads(op.open(f"http://127.0.0.1:{port}/api/optimize").read())
            self.assertGreater(len(d["manifest"]),5)
        finally: srv.shutdown(); srv.server_close()
if __name__=="__main__": unittest.main()
