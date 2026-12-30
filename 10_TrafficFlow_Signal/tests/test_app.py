"""Tests for TrafficFlow Signal."""
import json, os, tempfile, threading, unittest, urllib.request
from app import db, engine, server
class TrafficTests(unittest.TestCase):
    def setUp(self): self.tmp=tempfile.TemporaryDirectory(); self.dbp=os.path.join(self.tmp.name,"t.db"); db.init_db(self.dbp)
    def tearDown(self): self.tmp.cleanup()
    def test_webster_and_preemption(self):
        r=engine.compute_webster_timing({"N":800,"S":500,"E":250,"W":220})
        self.assertGreater(r["ns_green_s"],r["ew_green_s"])
        em=engine.compute_webster_timing({"N":400,"S":400,"E":400,"W":400},emergency_lane="E")
        self.assertGreater(em["ew_green_s"],em["ns_green_s"])
    def test_http(self):
        srv=server.create_server("127.0.0.1",0,self.dbp); port=srv.server_address[1]
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        try:
            op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            d=json.loads(op.open(f"http://127.0.0.1:{port}/api/snapshots").read())
            self.assertGreaterEqual(len(d["snapshots"]),4)
        finally: srv.shutdown(); srv.server_close()
if __name__=="__main__": unittest.main()
