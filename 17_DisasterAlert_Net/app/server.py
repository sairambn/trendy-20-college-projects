"""HTTP server for DisasterAlert Net (port 8117)."""
from __future__ import annotations
import argparse, json, mimetypes, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from app import engine
STATIC_DIR=os.path.join(os.path.dirname(os.path.dirname(__file__)),"static")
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
        if p=="/api/health": return self._json(200,{"status":"ok","service":"DisasterAlert Net"})
        if p=="/api/nodes": return self._json(200,{"nodes":engine.NODES,"edges":engine.EDGES})
        rel="index.html" if p in ("/","") else p.lstrip("/")
        fp=os.path.normpath(os.path.join(STATIC_DIR,rel))
        if not fp.startswith(os.path.normpath(STATIC_DIR)) or not os.path.isfile(fp): return self._json(404,{"error":"Not found"})
        d=open(fp,"rb").read(); self.send_response(200); self.send_header("Content-Type",mimetypes.guess_type(fp)[0] or "application/octet-stream"); self.send_header("Content-Length",str(len(d))); self.end_headers(); self.wfile.write(d)
    def do_POST(self):
        p=urlparse(self.path).path; n=int(self.headers.get("Content-Length","0"))
        try: b=json.loads(self.rfile.read(n).decode()) if n else {}
        except Exception: return self._json(400,{"error":"Invalid JSON body"})
        if p=="/api/risk": return self._json(200,engine.hazard_risk_score(float(b.get("rainfall_mm",110)),float(b.get("river_pct",75)),float(b.get("wind_kmh",85)),float(b.get("seismic_mag",3.2))))
        if p=="/api/route": return self._json(200,engine.dijkstra_safe_route(b.get("start","Z1"),b.get("goal","Z10"),b.get("avoid","flood")))
        return self._json(404,{"error":"Not found"})
def create_server(host="127.0.0.1",port=8117): return ThreadingHTTPServer((host,port),H)
def main():
    a=argparse.ArgumentParser(); a.add_argument("--host",default="127.0.0.1"); a.add_argument("--port",type=int,default=int(os.environ.get("PORT","8117"))); args=a.parse_args()
    s=create_server(args.host,args.port); print(f"DisasterAlert Net at http://{args.host}:{args.port}")
    try: s.serve_forever()
    except KeyboardInterrupt: s.shutdown()
if __name__=="__main__": main()
