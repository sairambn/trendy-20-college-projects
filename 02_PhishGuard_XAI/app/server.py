"""PhishGuard XAI HTTP Server (Python stdlib ThreadingHTTPServer, default port 8102).

Provides:
- REST API for URL scanning, Email/Smishing scanning, Dashboard analytics,
  Scan History & Search, Allowlist/Blocklist Rules CRUD, Benchmark Evaluation, and CSV Export.
- Hardened offline static asset serving with strict CSP and path traversal prevention.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import mimetypes
import os
import re
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from app import __version__, engine
from app.db import PhishGuardDB

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
MAX_BODY_BYTES = 256 * 1024  # 256 KB

# Ensure clean MIME types across Windows/Linux
mimetypes.add_type("text/css; charset=utf-8", ".css")
mimetypes.add_type("application/javascript; charset=utf-8", ".js")
mimetypes.add_type("image/svg+xml", ".svg")


def _csv_safe(value: Any) -> str:
    """Neutralize CSV formula injection (CWE-1236) for spreadsheet exports."""
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text


def make_handler(db: PhishGuardDB) -> type[BaseHTTPRequestHandler]:
    """Create a request handler bound to a PhishGuardDB instance."""

    class PhishGuardHandler(BaseHTTPRequestHandler):
        server_version = f"PhishGuardXAI/{__version__}"
        sys_version = ""

        def log_message(self, format: str, *args: Any) -> None:
            # Suppress noisy logs unless debugging
            if os.environ.get("PHISHGUARD_VERBOSE") == "1":
                super().log_message(format, *args)

        def _send_security_headers(self) -> None:
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
                "script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'",
            )

        def _send_json(self, payload: Any, status: int = HTTPStatus.OK) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self._send_security_headers()
            self.end_headers()
            self.wfile.write(body)

        def _send_csv(self, filename: str, content: str) -> None:
            body = content.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self._send_security_headers()
            self.end_headers()
            self.wfile.write(body)

        def _read_json_body(self) -> dict[str, Any]:
            raw_len = self.headers.get("Content-Length", "0")
            try:
                length = int(raw_len)
            except ValueError as exc:
                raise ValueError("Invalid Content-Length header.") from exc
            if length < 0 or length > MAX_BODY_BYTES:
                raise ValueError("Request payload exceeds maximum allowed size (256 KB).")
            if length == 0:
                return {}
            raw = self.rfile.read(length)
            try:
                data = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ValueError("Invalid JSON request body.") from exc
            if not isinstance(data, dict):
                raise ValueError("JSON payload must be an object.")
            return data

        def _serve_static(self, req_path: str) -> None:
            clean = req_path.split("?", 1)[0]
            if clean == "/":
                clean = "/index.html"
            rel = clean.lstrip("/")
            if not rel or ".." in rel.split("/"):
                self._send_json({"error": "Forbidden"}, HTTPStatus.FORBIDDEN)
                return

            candidate = (STATIC_DIR / rel).resolve()
            static_root = STATIC_DIR.resolve()
            try:
                candidate.relative_to(static_root)
            except ValueError:
                self._send_json({"error": "Forbidden"}, HTTPStatus.FORBIDDEN)
                return

            if not candidate.is_file():
                # Fallback to SPA index for client-side routes without extension
                if "." not in Path(rel).name:
                    candidate = (static_root / "index.html").resolve()
                else:
                    self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
                    return

            data = candidate.read_bytes()
            mime, _ = mimetypes.guess_type(str(candidate))
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", mime or "application/octet-stream")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-cache")
            self._send_security_headers()
            self.end_headers()
            self.wfile.write(data)

        # --------------------------------------------------------------
        # HTTP Method Dispatch
        # --------------------------------------------------------------

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            qs = parse_qs(parsed.query)

            try:
                if path == "/api/health":
                    self._send_json({
                        "status": "ok",
                        "service": "PhishGuard XAI",
                        "version": __version__,
                        "brands_tracked": len(engine.TARGET_BRANDS),
                    })
                    return

                if path == "/api/dashboard":
                    self._send_json(db.get_dashboard_summary())
                    return

                if path == "/api/scans":
                    q = qs.get("q", [""])[0]
                    scan_type = qs.get("type", ["all"])[0]
                    verdict = qs.get("verdict", ["all"])[0]
                    bench_only = qs.get("benchmark", ["0"])[0].lower() in ("1", "true", "yes")
                    limit = int(qs.get("limit", ["100"])[0])
                    offset = int(qs.get("offset", ["0"])[0])
                    scans = db.list_scans(
                        q=q,
                        scan_type=scan_type,
                        verdict=verdict,
                        benchmark_only=bench_only,
                        limit=limit,
                        offset=offset,
                    )
                    self._send_json({"scans": scans, "count": len(scans)})
                    return

                m_scan = re.fullmatch(r"/api/scans/(\d+)", path)
                if m_scan:
                    scan = db.get_scan(int(m_scan.group(1)))
                    if not scan:
                        self._send_json({"error": "Scan not found."}, HTTPStatus.NOT_FOUND)
                        return
                    self._send_json(scan)
                    return

                if path == "/api/rules":
                    rules = db.list_rules()
                    self._send_json({"rules": rules, "count": len(rules)})
                    return

                if path == "/api/benchmark":
                    threshold_raw = qs.get("threshold", ["50"])[0]
                    try:
                        threshold = max(5, min(95, int(threshold_raw)))
                    except ValueError:
                        threshold = 50
                    bench_scans = db.list_scans(benchmark_only=True, limit=500)
                    labeled = [s for s in bench_scans if s["label"] in ("phishing", "benign")]
                    metrics = engine.evaluate_benchmark(labeled, threshold=threshold)
                    self._send_json({
                        "metrics": metrics,
                        "samples": [
                            {
                                "id": s["id"],
                                "scan_type": s["scan_type"],
                                "target": s["target"],
                                "subject": s["subject"],
                                "label": s["label"],
                                "risk_score": s["risk_score"],
                                "verdict": s["verdict"],
                                "predicted": "phishing" if s["risk_score"] >= threshold else "benign",
                                "correct": (
                                    ("phishing" if s["risk_score"] >= threshold else "benign") == s["label"]
                                ),
                                "homograph_detected": bool(s["features"].get("homograph_detected")),
                            }
                            for s in labeled
                        ],
                    })
                    return

                if path == "/api/export/csv":
                    scans = db.list_scans(limit=500)
                    buf = io.StringIO()
                    writer = csv.writer(buf)
                    writer.writerow([
                        "ID", "Timestamp", "Type", "Target", "Subject", "Risk Score",
                        "Verdict", "Confidence", "Homograph", "Matched Brand",
                        "MITRE Techniques", "Benchmark Label", "Rule Override",
                    ])
                    for s in scans:
                        mitre_str = "; ".join(t["id"] for t in s["mitre_tags"])
                        rule_str = s["rule_override"]["rule_type"] if s.get("rule_override") else ""
                        writer.writerow([
                            s["id"],
                            _csv_safe(s["created_at"]),
                            _csv_safe(s["scan_type"]),
                            _csv_safe(s["target"]),
                            _csv_safe(s["subject"]),
                            s["risk_score"],
                            _csv_safe(s["verdict"]),
                            s["confidence"],
                            bool(s["features"].get("homograph_detected")),
                            _csv_safe(s["features"].get("matched_brand") or ""),
                            _csv_safe(mitre_str),
                            _csv_safe(s["label"] or ""),
                            _csv_safe(rule_str),
                        ])
                    self._send_csv("phishguard_xai_report.csv", buf.getvalue())
                    return

                if path.startswith("/api/"):
                    self._send_json({"error": "API endpoint not found."}, HTTPStatus.NOT_FOUND)
                    return

                self._serve_static(path)
            except ValueError as exc:
                self._send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
            except Exception as exc:  # pragma: no cover - defensive fallback
                self._send_json({"error": f"Internal server error: {exc}"}, HTTPStatus.INTERNAL_SERVER_ERROR)

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            try:
                body = self._read_json_body()

                if path == "/api/scan/url":
                    raw_url = str(body.get("url", "")).strip()
                    if not raw_url:
                        self._send_json({"error": "Field 'url' is required."}, HTTPStatus.BAD_REQUEST)
                        return
                    if len(raw_url) > 2048:
                        self._send_json({"error": "URL exceeds maximum length (2048 chars)."}, HTTPStatus.BAD_REQUEST)
                        return

                    # Check rules using decoded/raw hostname
                    pre = engine.extract_url_features(raw_url)
                    host = pre["features"].get("decoded_hostname") or pre["features"].get("hostname", "")
                    rule = db.match_rule(raw_url, hostname=host)
                    result = engine.analyze_url(raw_url, rule_override=rule)
                    result["subject"] = str(body.get("note", "")).strip()[:160]
                    saved = db.save_scan(result=result, is_benchmark=False)
                    self._send_json(saved, HTTPStatus.CREATED)
                    return

                if path == "/api/scan/email":
                    sender = str(body.get("sender", "")).strip()[:320]
                    reply_to = str(body.get("reply_to", "")).strip()[:320]
                    subject = str(body.get("subject", "")).strip()[:320]
                    content = str(body.get("body", "")).strip()[:20000]
                    channel = str(body.get("channel", "email")).strip().lower()
                    if not content and not subject:
                        self._send_json(
                            {"error": "Provide 'subject' or 'body' content to scan."},
                            HTTPStatus.BAD_REQUEST,
                        )
                        return

                    sender_dom = ""
                    m_dom = re.search(r"@([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})", sender)
                    if m_dom:
                        sender_dom = m_dom.group(1).lower()
                    rule = db.match_rule(sender, hostname=sender_dom) if sender else None
                    result = engine.analyze_email(
                        sender=sender,
                        subject=subject,
                        body=content,
                        reply_to=reply_to,
                        channel=channel,
                        rule_override=rule,
                    )
                    saved = db.save_scan(result=result, is_benchmark=False)
                    self._send_json(saved, HTTPStatus.CREATED)
                    return

                if path == "/api/rules":
                    rule_type = str(body.get("rule_type", "")).strip()
                    pattern = str(body.get("pattern", "")).strip()
                    match_mode = str(body.get("match_mode", "domain")).strip()
                    note = str(body.get("note", "")).strip()
                    created = db.add_rule(
                        rule_type=rule_type,
                        pattern=pattern,
                        match_mode=match_mode,
                        note=note,
                    )
                    self._send_json(created, HTTPStatus.CREATED)
                    return

                self._send_json({"error": "API endpoint not found."}, HTTPStatus.NOT_FOUND)
            except ValueError as exc:
                self._send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
            except Exception as exc:  # pragma: no cover
                self._send_json({"error": f"Internal server error: {exc}"}, HTTPStatus.INTERNAL_SERVER_ERROR)

        def do_DELETE(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path

            m_scan = re.fullmatch(r"/api/scans/(\d+)", path)
            if m_scan:
                ok = db.delete_scan(int(m_scan.group(1)))
                if not ok:
                    self._send_json({"error": "Scan not found."}, HTTPStatus.NOT_FOUND)
                    return
                self._send_json({"deleted": True, "id": int(m_scan.group(1))})
                return

            m_rule = re.fullmatch(r"/api/rules/(\d+)", path)
            if m_rule:
                ok = db.delete_rule(int(m_rule.group(1)))
                if not ok:
                    self._send_json({"error": "Rule not found."}, HTTPStatus.NOT_FOUND)
                    return
                self._send_json({"deleted": True, "id": int(m_rule.group(1))})
                return

            self._send_json({"error": "API endpoint not found."}, HTTPStatus.NOT_FOUND)

    return PhishGuardHandler


def create_server(
    host: str = "127.0.0.1",
    port: int = 8102,
    db_path: str | Path | None = None,
) -> tuple[ThreadingHTTPServer, PhishGuardDB]:
    db = PhishGuardDB(db_path=db_path)
    handler_cls = make_handler(db)
    httpd = ThreadingHTTPServer((host, port), handler_cls)
    return httpd, db


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="PhishGuard XAI Web Server")
    parser.add_argument(
        "--host",
        default=os.environ.get("HOST", "127.0.0.1"),
        help="Bind host (default: 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("PORT", "8102")),
        help="Bind port (default: 8102)",
    )
    parser.add_argument(
        "--db",
        default=os.environ.get("PHISHGUARD_DB_PATH", ""),
        help="Optional custom SQLite database path",
    )
    args = parser.parse_args(argv)

    httpd, db = create_server(
        host=args.host,
        port=args.port,
        db_path=args.db or None,
    )
    actual_host, actual_port = httpd.server_address[:2]
    print(f"PhishGuard XAI v{__version__} listening on http://{actual_host}:{actual_port}")
    print(f"Database: {db.db_path}")
    print("Press Ctrl+C to stop.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down PhishGuard XAI...")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main(sys.argv[1:])
