"""HTTP server for ChurnRadar B2B (port 8115)."""
from __future__ import annotations
import argparse, csv, io, json, mimetypes, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from app import db
STATIC_DIR=os.path.join(os.path.dirname(os.path.dirname(__file__)),"static")

def _csv_safe(v):
    if isinstance(v, (int, float)): return v
    s = "" if v is None else str(v)
    return "'" + s if s.startswith(("=", "+", "-", "@", "\t", "\r")) else s

def make_handler(db_path):
    class H(BaseHTTPRequestHandler):
        def end_headers(self):
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "SAMEORIGIN")
            self.send_header("Referrer-Policy", "same-origin")
            super().end_headers()
        def log_message(self,*a): return
        def _json(self,c,d):
            b=json.dumps(d).encode(); self.send_response(c); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
        def do_GET(self):
            p=urlparse(self.path).path
            if p == "/api/export/csv":
                rows = db.dashboard(db_path)["accounts"]
                cols = ["name","mrr_inr","usage_drop_pct","support_tickets_30d","nps","churn_prob_pct","health_score","tier","arr_at_risk_inr"]
                buf = io.StringIO(); w = csv.writer(buf); w.writerow(cols)
                for r in rows: w.writerow([_csv_safe(r.get(k)) for k in cols])
                data = buf.getvalue().encode("utf-8")
                self.send_response(200); self.send_header("Content-Type","text/csv; charset=utf-8")
                self.send_header("Content-Disposition",'attachment; filename="churnradar_accounts.csv"')
                self.send_header("Content-Length",str(len(data))); self.end_headers(); return self.wfile.write(data)
            if p=="/api/health": return self._json(200,{"status":"ok","service":"ChurnRadar B2B"})
            if p=="/api/dashboard": return self._json(200,db.dashboard(db_path))
            rel="index.html" if p in ("/","") else p.lstrip("/")
            fp=os.path.normpath(os.path.join(STATIC_DIR,rel))
            if not fp.startswith(os.path.normpath(STATIC_DIR)) or not os.path.isfile(fp): return self._json(404,{"error":"Not found"})
            d=open(fp,"rb").read(); self.send_response(200); self.send_header("Content-Type",mimetypes.guess_type(fp)[0] or "application/octet-stream"); self.send_header("Content-Length",str(len(d))); self.end_headers(); self.wfile.write(d)
        def do_POST(self):
            p=urlparse(self.path).path; n=int(self.headers.get("Content-Length","0"))
            try: b=json.loads(self.rfile.read(n).decode()) if n else {}
            except Exception: return self._json(400,{"error":"Invalid JSON body"})
            try:
                if p=="/api/accounts": return self._json(201,db.add_account(b,db_path))
            except (KeyError, ValueError, TypeError) as e: return self._json(400,{"error":str(e)})
            return self._json(404,{"error":"Not found"})
        def do_DELETE(self):
            p=urlparse(self.path).path
            if p.startswith("/api/accounts/"):
                try: aid=int(p.rsplit("/",1)[-1])
                except ValueError: return self._json(400,{"error":"Invalid account id"})
                ok=db.delete_account(aid,db_path)
                return self._json(200 if ok else 404,{"deleted":ok})
            return self._json(404,{"error":"Not found"})
    return H
def create_server(host="127.0.0.1",port=8115,db_path=db.DB_PATH):
    db.init_db(db_path); return ThreadingHTTPServer((host,port),make_handler(db_path))
def main():
    a=argparse.ArgumentParser(); a.add_argument("--host",default="127.0.0.1"); a.add_argument("--port",type=int,default=int(os.environ.get("PORT","8115"))); args=a.parse_args()
    s=create_server(args.host,args.port); print(f"ChurnRadar B2B at http://{args.host}:{args.port}")
    try: s.serve_forever()
    except KeyboardInterrupt: s.shutdown()
if __name__=="__main__": main()
