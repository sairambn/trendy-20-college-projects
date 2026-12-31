"""HTTP server for DisasterAlert Net (port 8117) with SQLite CRUD & CSV export."""
from __future__ import annotations
import argparse, csv, io, json, mimetypes, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from app import db, engine

STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
def _csv_safe(v):
    if isinstance(v, (int, float)): return v
    s = "" if v is None else str(v)
    return "'" + s if s.startswith(("=", "+", "-", "@", "\t", "\r")) else s

def make_handler(db_path):
    class H(BaseHTTPRequestHandler):
        def end_headers(self):
            self.send_header("X-Content-Type-Options", "nosniff"); self.send_header("X-Frame-Options", "SAMEORIGIN"); self.send_header("Referrer-Policy", "same-origin"); super().end_headers()
        def log_message(self, *a): return
        def _json(self, c, d):
            b = json.dumps(d).encode(); self.send_response(c); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        def do_GET(self):
            p = urlparse(self.path).path
            if p == "/api/health": return self._json(200, {"status": "ok", "service": "DisasterAlert Net"})
            if p == "/api/nodes": return self._json(200, {"nodes": engine.NODES, "edges": engine.EDGES})
            if p == "/api/alerts": return self._json(200, {"alerts": db.list_alerts(db_path)})
            if p == "/api/export/csv":
                buf = io.StringIO(); w = csv.writer(buf)
                w.writerow(["id","title","start_zone","goal_zone","avoid_hazard","composite_risk","level","route_path","risk_cost","created_at"])
                for r in db.list_alerts(db_path):
                    w.writerow([r["id"],_csv_safe(r["title"]),r["start_zone"],r["goal_zone"],r["avoid_hazard"],r["composite_risk"],r["level"],_csv_safe(r["route_path"]),r["risk_cost"],r["created_at"]])
                d = buf.getvalue().encode("utf-8")
                self.send_response(200); self.send_header("Content-Type", "text/csv"); self.send_header("Content-Disposition", 'attachment; filename="disaster_alerts.csv"'); self.send_header("Content-Length", str(len(d))); self.end_headers(); return self.wfile.write(d)
            if p.startswith("/api/") or ".." in p or "%2e" in p.lower(): return self._json(404, {"error": "Not found"})
            rel = "index.html" if p in ("/", "") else p.lstrip("/")
            fp = os.path.normpath(os.path.join(STATIC_DIR, rel))
            if not fp.startswith(os.path.normpath(STATIC_DIR)) or not os.path.isfile(fp): return self._json(404, {"error": "Not found"})
            d = open(fp, "rb").read(); self.send_response(200); self.send_header("Content-Type", mimetypes.guess_type(fp)[0] or "application/octet-stream"); self.send_header("Content-Length", str(len(d))); self.end_headers(); self.wfile.write(d)
        def do_POST(self):
            p = urlparse(self.path).path; n = int(self.headers.get("Content-Length", "0"))
            try: b = json.loads(self.rfile.read(n).decode()) if n else {}
            except Exception: return self._json(400, {"error": "Invalid JSON body"})
            if p == "/api/risk": return self._json(200, engine.hazard_risk_score(float(b.get("rainfall_mm",110)),float(b.get("river_pct",75)),float(b.get("wind_kmh",85)),float(b.get("seismic_mag",3.2))))
            if p == "/api/route": return self._json(200, engine.dijkstra_safe_route(b.get("start","Z1"),b.get("goal","Z10"),b.get("avoid","flood")))
            if p == "/api/alerts": return self._json(201, db.save_alert(b.get("title","Evacuation Alert"),b.get("start","Z1"),b.get("goal","Z10"),b.get("avoid","flood"),b.get("rainfall_mm",110),b.get("river_pct",75),b.get("wind_kmh",85),b.get("seismic_mag",3.2),db_path))
            return self._json(404, {"error": "Not found"})
        def do_DELETE(self):
            p = urlparse(self.path).path
            if p.startswith("/api/alerts/"):
                try: aid = int(p.rsplit("/", 1)[-1])
                except ValueError: return self._json(400, {"error": "Invalid ID"})
                ok = db.delete_alert(aid, db_path); return self._json(200 if ok else 404, {"deleted": ok})
            return self._json(404, {"error": "Not found"})
    return H

def create_server(host="127.0.0.1", port=8117, db_path=db.DB_PATH):
    db.init_db(db_path); return ThreadingHTTPServer((host, port), make_handler(db_path))
def main():
    a = argparse.ArgumentParser(); a.add_argument("--host", default="127.0.0.1"); a.add_argument("--port", type=int, default=int(os.environ.get("PORT","8117"))); args = a.parse_args()
    s = create_server(args.host, args.port); print(f"DisasterAlert Net at http://{args.host}:{args.port}")
    try: s.serve_forever()
    except KeyboardInterrupt: s.shutdown()
if __name__ == "__main__": main()
