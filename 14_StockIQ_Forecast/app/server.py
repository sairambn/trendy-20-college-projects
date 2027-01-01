"""HTTP server for StockIQ Forecast (port 8114)."""
from __future__ import annotations
import argparse, csv, io, json, mimetypes, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse
from app import db, engine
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
                rows = db.list_analyzed(db_path)
                cols = ["code","name","matrix_class","annual_value_inr","on_hand","eoq","safety_stock","reorder_point","days_of_cover","status"]
                buf = io.StringIO(); w = csv.writer(buf); w.writerow(cols)
                for r in rows: w.writerow([_csv_safe(r.get(k)) for k in cols])
                data = buf.getvalue().encode("utf-8")
                self.send_response(200); self.send_header("Content-Type","text/csv; charset=utf-8")
                self.send_header("Content-Disposition",'attachment; filename="stockiq_skus.csv"')
                self.send_header("Content-Length",str(len(data))); self.end_headers(); return self.wfile.write(data)
            if p=="/api/health": return self._json(200,{"status":"ok","service":"StockIQ Forecast"})
            if p=="/api/skus":
                skus=db.list_analyzed(db_path)
                return self._json(200,{"skus":skus,"reorder_alerts":sum(1 for s in skus if s["status"]=="REORDER_NOW"),"total_value_inr":sum(s["annual_value_inr"] for s in skus)})
            rel="index.html" if p in ("/","") else p.lstrip("/")
            fp=os.path.normpath(os.path.join(STATIC_DIR,rel))
            if not fp.startswith(os.path.normpath(STATIC_DIR)) or not os.path.isfile(fp): return self._json(404,{"error":"Not found"})
            d=open(fp,"rb").read(); self.send_response(200); self.send_header("Content-Type",mimetypes.guess_type(fp)[0] or "application/octet-stream"); self.send_header("Content-Length",str(len(d))); self.end_headers(); self.wfile.write(d)
        def do_POST(self):
            p=urlparse(self.path).path; n=int(self.headers.get("Content-Length","0"))
            try: b=json.loads(self.rfile.read(n).decode()) if n else {}
            except Exception: return self._json(400,{"error":"Invalid JSON body"})
            try:
                if p=="/api/skus": return self._json(201,{"skus":db.add_sku(b,db_path)})
                if p=="/api/forecast": return self._json(200,engine.exp_smoothing_forecast([float(x) for x in b.get("history",[])],float(b.get("alpha",0.35))))
            except (KeyError, ValueError, TypeError) as e: return self._json(400,{"error":str(e)})
            return self._json(404,{"error":"Not found"})
        def do_DELETE(self):
            p=urlparse(self.path).path
            if p.startswith("/api/skus/"):
                code=unquote(p.split("/api/skus/",1)[1]).strip()
                if not code: return self._json(400,{"error":"Invalid SKU code"})
                ok=db.delete_sku(code,db_path)
                return self._json(200 if ok else 404,{"deleted":ok})
            return self._json(404,{"error":"Not found"})
    return H
def create_server(host="127.0.0.1",port=8114,db_path=db.DB_PATH):
    db.init_db(db_path); return ThreadingHTTPServer((host,port),make_handler(db_path))
def main():
    a=argparse.ArgumentParser(); a.add_argument("--host",default="127.0.0.1"); a.add_argument("--port",type=int,default=int(os.environ.get("PORT","8114"))); args=a.parse_args()
    s=create_server(args.host,args.port); print(f"StockIQ Forecast at http://{args.host}:{args.port}")
    try: s.serve_forever()
    except KeyboardInterrupt: s.shutdown()
if __name__=="__main__": main()
