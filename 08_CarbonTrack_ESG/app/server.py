"""HTTP server for CarbonTrack ESG (port 8108)."""
from __future__ import annotations
import argparse, csv, io, json, mimetypes, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from app import db, engine

STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")


def _csv_safe(v):
    if isinstance(v, (int, float)):
        return v
    s = "" if v is None else str(v)
    return "'" + s if s.startswith(("=", "+", "-", "@", "\t", "\r")) else s

def make_handler(db_path: str):
    class H(BaseHTTPRequestHandler):
        def end_headers(self):
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "SAMEORIGIN")
            self.send_header("Referrer-Policy", "same-origin")
            super().end_headers()
        def log_message(self, *a): return
        def _json(self, code, data):
            b = json.dumps(data).encode("utf-8")
            self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        def _body(self):
            n = int(self.headers.get("Content-Length", "0"))
            try:
                return json.loads(self.rfile.read(n).decode()) if n else {}
            except (UnicodeDecodeError, json.JSONDecodeError) as e:
                raise ValueError(f"Invalid JSON body: {e}") from e
        def do_GET(self):
            p = urlparse(self.path).path
            if p == "/api/health": return self._json(200, {"status": "ok", "service": "CarbonTrack ESG"})
            if p == "/api/factors": return self._json(200, {"factors": engine.EMISSION_FACTORS, "levers": engine.ABATEMENT_LEVERS})
            if p == "/api/dashboard":
                entries = db.list_entries(db_path)
                summary = engine.summarize_inventory(entries)
                return self._json(200, {"summary": summary, "entries": entries, "plan": engine.plan_net_zero(summary)})
            if p == "/api/export/csv":
                buf = io.StringIO(); w = csv.writer(buf)
                w.writerow(["id","facility","period","scope","label","quantity","unit","tco2e"])
                for e in db.list_entries(db_path): w.writerow([e["id"],_csv_safe(e["facility"]),_csv_safe(e["period"]),e["scope"],_csv_safe(e["label"]),e["quantity"],e["unit"],e["tco2e"]])
                d = buf.getvalue().encode("utf-8")
                self.send_response(200); self.send_header("Content-Type", "text/csv"); self.send_header("Content-Disposition", 'attachment; filename="carbontrack_esg.csv"')
                self.send_header("Content-Length", str(len(d))); self.end_headers(); return self.wfile.write(d)
            rel = "index.html" if p in ("/", "") else p.lstrip("/")
            fp = os.path.normpath(os.path.join(STATIC_DIR, rel))
            if not fp.startswith(os.path.normpath(STATIC_DIR)) or not os.path.isfile(fp): return self._json(404, {"error": "Not found"})
            d = open(fp, "rb").read()
            self.send_response(200); self.send_header("Content-Type", mimetypes.guess_type(fp)[0] or "application/octet-stream")
            self.send_header("Content-Length", str(len(d))); self.end_headers(); self.wfile.write(d)
        def do_POST(self):
            p = urlparse(self.path).path
            try:
                body = self._body()
                if p == "/api/entries": return self._json(201, db.add_entry(body, db_path))
                if p == "/api/plan":
                    s = engine.summarize_inventory(db.list_entries(db_path))
                    return self._json(200, engine.plan_net_zero(s, body.get("levers"), int(body.get("target_year", 2040))))
                return self._json(404, {"error": "Not found"})
            except ValueError as e: return self._json(400, {"error": str(e)})
        def do_DELETE(self):
            p = urlparse(self.path).path
            if p.startswith("/api/entries/"):
                try:
                    eid = int(p.rsplit("/", 1)[-1])
                except ValueError:
                    return self._json(400, {"error": "Invalid entry id"})
                ok = db.delete_entry(eid, db_path)
                return self._json(200 if ok else 404, {"deleted": ok})
            return self._json(404, {"error": "Not found"})
    return H

def create_server(host="127.0.0.1", port=8108, db_path=db.DB_PATH):
    db.init_db(db_path); return ThreadingHTTPServer((host, port), make_handler(db_path))
def main():
    a = argparse.ArgumentParser(); a.add_argument("--host", default="127.0.0.1"); a.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8108"))); args = a.parse_args()
    s = create_server(args.host, args.port); print(f"CarbonTrack ESG at http://{args.host}:{args.port}")
    try: s.serve_forever()
    except KeyboardInterrupt: s.shutdown()
if __name__ == "__main__": main()
