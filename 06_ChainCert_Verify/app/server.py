"""HTTP REST server for ChainCert Verify (default port 8106)."""
from __future__ import annotations

import argparse
import csv
import io
import json
import mimetypes
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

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

        def _send_json(self, code: int, payload: dict | list) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self) -> dict:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            return json.loads(raw.decode("utf-8"))

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            try:
                if path == "/api/health":
                    return self._send_json(200, {"status": "ok", "service": "ChainCert Verify"})
                if path == "/api/dashboard":
                    blocks, by_block = db.get_chain_data(db_path)
                    audit = engine.verify_chain(blocks, by_block)
                    certs = db.list_certificates(db_path)
                    logs = db.get_logs(db_path)
                    return self._send_json(200, {
                        "total_blocks": len(blocks),
                        "total_certificates": len(certs),
                        "revoked_count": sum(1 for c in certs if c["revoked"]),
                        "chain_valid": audit["chain_valid"],
                        "issue_count": audit["issue_count"],
                        "avg_mine_ms": round(sum(b.get("mine_ms", 0) for b in blocks) / max(len(blocks), 1), 2),
                        "recent_logs": logs[:10],
                        "blocks": blocks,
                        "certificates": certs,
                    })
                if path == "/api/chain":
                    blocks, by_block = db.get_chain_data(db_path)
                    audit = engine.verify_chain(blocks, by_block)
                    enriched = []
                    status_map = {s["block_index"]: s for s in audit["block_statuses"]}
                    for b in blocks:
                        bi = int(b["block_index"])
                        enriched.append({**b, "certs": by_block.get(bi, []), "valid": status_map[bi]["valid"], "issues": status_map[bi]["issues"]})
                    return self._send_json(200, {"chain_valid": audit["chain_valid"], "issues": audit["issues"], "blocks": enriched})
                if path == "/api/certificates":
                    return self._send_json(200, {"certificates": db.list_certificates(db_path)})
                if path.startswith("/api/verify/"):
                    cid = path.split("/api/verify/", 1)[1]
                    return self._send_json(200, db.verify_certificate_id(cid, db_path))
                if path.startswith("/api/qr/"):
                    cid = path.split("/api/qr/", 1)[1]
                    return self._send_json(200, {"cert_id": cid, "matrix": engine.make_qr_matrix(f"CHAINCERT:{cid}")})
                if path == "/api/export/csv":
                    certs = db.list_certificates(db_path)
                    buf = io.StringIO()
                    w = csv.writer(buf)
                    w.writerow(["cert_id", "block_index", "student_name", "roll_number", "degree", "department", "cgpa", "issue_date", "revoked", "cert_hash"])
                    for c in certs:
                        w.writerow([c["cert_id"], c["block_index"], _csv_safe(c["student_name"]), c["roll_number"], c["degree"], _csv_safe(c["department"]), c["cgpa"], c["issue_date"], c["revoked"], c["cert_hash"]])
                    data = buf.getvalue().encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/csv; charset=utf-8")
                    self.send_header("Content-Disposition", 'attachment; filename="chaincert_ledger.csv"')
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    return self.wfile.write(data)
                if path == "/api/logs":
                    return self._send_json(200, {"logs": db.get_logs(db_path)})
                # Static files
                rel = "index.html" if path in ("/", "") else path.lstrip("/")
                target = os.path.normpath(os.path.join(STATIC_DIR, rel))
                if not target.startswith(os.path.normpath(STATIC_DIR)) or not os.path.isfile(target):
                    return self._send_json(404, {"error": "Not found"})
                ctype, _ = mimetypes.guess_type(target)
                with open(target, "rb") as fh:
                    content = fh.read()
                self.send_response(200)
                self.send_header("Content-Type", ctype or "application/octet-stream")
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)
            except Exception as exc:
                self._send_json(500, {"error": str(exc)})

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            try:
                body = self._read_json()
                if path == "/api/issue":
                    res = db.issue_certificate(body, db_path)
                    return self._send_json(201, res)
                if path == "/api/tamper":
                    res = db.tamper_certificate(str(body.get("cert_id", "")), float(body.get("cgpa", 9.99)), db_path)
                    return self._send_json(200, res)
                if path == "/api/repair":
                    res = db.repair_certificate_hash(str(body.get("cert_id", "")), db_path)
                    return self._send_json(200, res)
                if path == "/api/revoke":
                    res = db.revoke_certificate(str(body.get("cert_id", "")), bool(body.get("revoked", True)), db_path)
                    return self._send_json(200, res)
                return self._send_json(404, {"error": "Endpoint not found"})
            except ValueError as exc:
                return self._send_json(400, {"error": str(exc)})
            except KeyError as exc:
                return self._send_json(404, {"error": str(exc)})
            except Exception as exc:
                return self._send_json(500, {"error": str(exc)})

    return Handler


def create_server(host: str = "127.0.0.1", port: int = 8106, db_path: str = db.DB_PATH) -> ThreadingHTTPServer:
    db.init_db(db_path)
    return ThreadingHTTPServer((host, port), make_handler(db_path))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8106")))
    args = parser.parse_args()
    srv = create_server(args.host, args.port)
    print(f"ChainCert Verify running at http://{args.host}:{args.port}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        srv.shutdown()


if __name__ == "__main__":
    main()
