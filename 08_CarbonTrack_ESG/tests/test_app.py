"""Tests for CarbonTrack ESG."""
import json, os, tempfile, threading, unittest, urllib.request
from app import db, engine, server
class CarbonTests(unittest.TestCase):
    def setUp(self): self.tmp=tempfile.TemporaryDirectory(); self.dbp=os.path.join(self.tmp.name,"c.db"); db.init_db(self.dbp)
    def tearDown(self): self.tmp.cleanup()
    def test_scope_calc_and_plan(self):
        e=engine.calc_entry_tco2e("electricity_kwh",1000)
        self.assertEqual(e["scope"],2); self.assertAlmostEqual(e["tco2e"],0.82,places=3)
        s=engine.summarize_inventory(db.list_entries(self.dbp))
        self.assertGreater(s["total_tco2e"],0)
        p=engine.plan_net_zero(s,["solar_ppa","ev_fleet"])
        self.assertGreater(p["abated_tco2e"],0)
    def test_http(self):
        srv=server.create_server("127.0.0.1",0,self.dbp); port=srv.server_address[1]
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        try:
            op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            d=json.loads(op.open(f"http://127.0.0.1:{port}/api/dashboard").read())
            self.assertGreaterEqual(d["summary"]["entry_count"],10)
        finally: srv.shutdown(); srv.server_close()
if __name__=="__main__": unittest.main()
