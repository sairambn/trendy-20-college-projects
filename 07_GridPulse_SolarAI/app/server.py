"""HTTP REST server for GridPulse SolarAI (port 8107)."""
from __future__ import annotations

import argparse
import csv
import io
import json
import mimetypes
import os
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
    class Handler(BaseHTTPRequestHandler):
        def end_headers(self):
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "SAMEORIGIN")
            self.send_header("Referrer-Policy", "same-origin")
            super().end_headers()
        def log_message(self, fmt: str, *args) -> None:
            return

        def _json(self, code: int, payload: dict | list) -> None:
            b = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def _body(self) -> dict:
            n = int(self.headers.get("Content-Length", "0"))
            return json.loads(self.rfile.read(n).decode("utf-8")) if n > 0 else {}

        def do_GET(self) -> None:
            path = urlparse(self.path).path
            if path == "/api/health":
                return self._json(200, {"status": "ok", "service": "GridPulse SolarAI"})
            if path == "/api/cities":
                return self._json(200, {"cities": engine.CITY_IRRADIANCE})
            if path == "/api/quotes":
                return self._json(200, {"quotes": db.list_quotes(db_path)})
            if path == "/api/dashboard":
                quotes = db.list_quotes(db_path)
                total_kw = round(sum(q["array_kw"] for q in quotes), 1)
                total_co2 = round(sum(q["co2_saved_tons_25y"] for q in quotes), 1)
                avg_irr = round(sum(q["irr_pct"] for q in quotes) / max(len(quotes), 1), 2)
                avg_payback = round(sum(q["payback_years"] for q in quotes) / max(len(quotes), 1), 2)
                return self._json(200, {"count": len(quotes), "total_kw": total_kw, "total_co2_tons": total_co2, "avg_irr_pct": avg_irr, "avg_payback_years": avg_payback, "quotes": quotes})
            if path == "/api/export/csv":
                buf = io.StringIO()
                w = csv.writer(buf)
                w.writerow(["id", "site_name", "city", "array_kw", "battery_kwh", "net_capex_inr", "year1_savings_inr", "payback_years", "irr_pct", "co2_saved_tons_25y"])
                for q in db.list_quotes(db_path):
                    w.writerow([q["id"], _csv_safe(q["site_name"]), _csv_safe(q["city"]), q["array_kw"], q["battery_kwh"], q["net_capex_inr"], q["year1_savings_inr"], q["payback_years"], q["irr_pct"], q["co2_saved_tons_25y"]])
                data = buf.getvalue().encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/csv; charset=utf-8")
                self.send_header("Content-Disposition", 'attachment; filename="gridpulse_quotes.csv"')
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                return self.wfile.write(data)
            rel = "index.html" if path in ("/", "") else path.lstrip("/")
            fp = os.path.normpath(os.path.join(STATIC_DIR, rel))
            if not fp.startswith(os.path.normpath(STATIC_DIR)) or not os.path.isfile(fp):
                return self._json(404, {"error": "Not found"})
            ct, _ = mimetypes.guess_type(fp)
            data = open(fp, "rb").read()
            self.send_response(200)
            self.send_header("Content-Type", ct or "application/octet-stream")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self) -> None:
            path = urlparse(self.path).path
            try:
                body = self._body()
                if path == "/api/simulate":
                    return self._json(200, engine.simulate_microgrid(body))
                if path == "/api/quotes":
                    return self._json(201, db.save_quote(body, db_path))
                return self._json(404, {"error": "Not found"})
            except ValueError as e:
                return self._json(400, {"error": str(e)})

        def do_DELETE(self) -> None:
            path = urlparse(self.path).path
            if path.startswith("/api/quotes/"):
                qid = int(path.rsplit("/", 1)[-1])
                ok = db.delete_quote(qid, db_path)
                return self._json(200 if ok else 404, {"deleted": ok})
            return self._json(404, {"error": "Not found"})

    return Handler


def create_server(host: str = "127.0.0.1", port: int = 8107, db_path: str = db.DB_PATH) -> ThreadingHTTPServer:
    db.init_db(db_path)
    return ThreadingHTTPServer((host, port), make_handler(db_path))


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    p.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8107")))
    a = p.parse_args()
    s = create_server(a.host, a.port)
    print(f"GridPulse SolarAI running at http://{a.host}:{a.port}")
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        s.shutdown()


if __name__ == "__main__":
    main()
