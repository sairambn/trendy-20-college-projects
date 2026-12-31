"""HTTP server for FoodGuard Fresh (port 8120) with SQLite CRUD & CSV export."""
from __future__ import annotations
import argparse, csv, io, json, mimetypes, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from app import db, engine
STATIC_DIR=os.path.join(os.path.dirname(os.path.dirname(__file__)),"static")
def _csv_safe(v):
    if isinstance(v,(int,float)): return v
    s="" if v is None else str(v); return "'"+s if s.startswith(("=","+","-","@","\t","\r")) else s
def make_handler(db_path):
    class H(BaseHTTPRequestHandler):
        def end_headers(self):
            self.send_header("X-Content-Type-Options","nosniff"); self.send_header("X-Frame-Options","SAMEORIGIN"); self.send_header("Referrer-Policy","same-origin"); super().end_headers()
        def log_message(self,*a): return
        def _json(self,c,d):
            b=json.dumps(d).encode(); self.send_response(c); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
        def do_GET(self):
            p=urlparse(self.path).path
            if p=="/api/health": return self._json(200,{"status":"ok","service":"FoodGuard Fresh"})
            if p=="/api/menu": return self._json(200,engine.menu_engineering())
            if p=="/api/items": return self._json(200,{"items":list(engine.ITEMS.keys())})
            if p=="/api/batches": return self._json(200,{"batches":db.list_batches(db_path)})
            if p=="/api/export/csv":
                buf=io.StringIO(); w=csv.writer(buf); w.writerow(["id","batch_name","item","temp_c","hours_elapsed","humidity_pct","freshness_pct","remaining_hours","status","accel","created_at"])
                for r in db.list_batches(db_path): w.writerow([r["id"],_csv_safe(r["batch_name"]),_csv_safe(r["item"]),r["temp_c"],r["hours_elapsed"],r["humidity_pct"],r["freshness_pct"],r["remaining_hours"],r["status"],r["accel"],r["created_at"]])
                d=buf.getvalue().encode("utf-8"); self.send_response(200); self.send_header("Content-Type","text/csv"); self.send_header("Content-Disposition",'attachment; filename="foodguard_batches.csv"'); self.send_header("Content-Length",str(len(d))); self.end_headers(); return self.wfile.write(d)
            if p.startswith("/api/") or ".." in p or "%2e" in p.lower(): return self._json(404,{"error":"Not found"})
            rel="index.html" if p in ("/","") else p.lstrip("/")
            fp=os.path.normpath(os.path.join(STATIC_DIR,rel))
            if not fp.startswith(os.path.normpath(STATIC_DIR)) or not os.path.isfile(fp): return self._json(404,{"error":"Not found"})
            d=open(fp,"rb").read(); self.send_response(200); self.send_header("Content-Type",mimetypes.guess_type(fp)[0] or "application/octet-stream"); self.send_header("Content-Length",str(len(d))); self.end_headers(); self.wfile.write(d)
        def do_POST(self):
            p=urlparse(self.path).path; n=int(self.headers.get("Content-Length","0"))
            try: b=json.loads(self.rfile.read(n).decode()) if n else {}
            except Exception: return self._json(400,{"error":"Invalid JSON body"})
            if p=="/api/predict": return self._json(200,engine.predict_shelf_life(b.get("item","Fresh Milk"),float(b.get("temp_c",6)),float(b.get("hours",24)),float(b.get("humidity",75))))
            if p=="/api/batches": return self._json(201,db.save_batch(b.get("batch_name","Batch"),b.get("item","Fresh Milk"),b.get("temp_c",6),b.get("hours",24),b.get("humidity",75),db_path))
            return self._json(404,{"error":"Not found"})
        def do_DELETE(self):
            p=urlparse(self.path).path
            if p.startswith("/api/batches/"):
                try: bid=int(p.rsplit("/",1)[-1])
                except ValueError: return self._json(400,{"error":"Invalid ID"})
                ok=db.delete_batch(bid,db_path); return self._json(200 if ok else 404,{"deleted":ok})
            return self._json(404,{"error":"Not found"})
    return H
def create_server(host="127.0.0.1",port=8120,db_path=db.DB_PATH):
    db.init_db(db_path); return ThreadingHTTPServer((host,port),make_handler(db_path))
def main():
    a=argparse.ArgumentParser(); a.add_argument("--host",default="127.0.0.1"); a.add_argument("--port",type=int,default=int(os.environ.get("PORT","8120"))); args=a.parse_args()
    s=create_server(args.host,args.port); print(f"FoodGuard Fresh at http://{args.host}:{args.port}")
    try: s.serve_forever()
    except KeyboardInterrupt: s.shutdown()
if __name__=="__main__": main()
