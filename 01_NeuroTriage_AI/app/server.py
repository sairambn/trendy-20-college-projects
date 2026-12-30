"""
HTTP Server & REST JSON API for NeuroTriage AI.

Uses pure Python 3 stdlib (http.server.ThreadingHTTPServer).
Serves static SPA assets from ../static/ and REST endpoints under /api/*.
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Optional, Tuple
from urllib.parse import parse_qs, unquote, urlparse

# Ensure package root is importable when run directly as `python app/server.py`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import __app_name__, __version__
from app.db import (
    DEFAULT_DB_PATH,
    add_override,
    add_vitals_reading,
    create_patient,
    delete_patient,
    export_patients_csv,
    get_dashboard_data,
    get_patient,
    get_validation_metrics,
    init_db,
    list_patients,
    update_patient,
)
from app.engine import COMORBIDITY_OPTIONS, ESI_META, SAMPLE_PRESETS, assess_patient

STATIC_DIR = PROJECT_ROOT / "static"
MAX_BODY_BYTES = 2 * 1024 * 1024  # 2 MB

_PATIENT_ITEM_RE = re.compile(r"^/api/patients/(\d+)$")
_PATIENT_VITALS_RE = re.compile(r"^/api/patients/(\d+)/vitals$")
_PATIENT_OVERRIDE_RE = re.compile(r"^/api/patients/(\d+)/override$")

mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("image/svg+xml", ".svg")


def make_handler(db_path: Path = DEFAULT_DB_PATH, static_dir: Path = STATIC_DIR):
    """Factory creating a request handler bound to a specific DB & static path."""

    class NeuroTriageHandler(BaseHTTPRequestHandler):
        server_version = f"NeuroTriageAI/{__version__}"

        def log_message(self, format: str, *args: Any) -> None:
            if os.environ.get("NEUROTRIAGE_QUIET") == "1":
                return
            sys.stderr.write(f"[NeuroTriage] {self.address_string()} - {format % args}\n")

        # ------------------------------------------------------------------
        # Response helpers
        # ------------------------------------------------------------------
        def _send_security_headers(self) -> None:
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "same-origin")
            self.send_header("Cache-Control", "no-store")

        def _send_json(self, status: int, data: Any) -> None:
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self._send_security_headers()
            self.end_headers()
            self.wfile.write(body)

        def _send_error_json(self, status: int, message: str) -> None:
            self._send_json(status, {"error": message, "status": status})

        def _read_json_body(self) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
            length_raw = self.headers.get("Content-Length", "0")
            try:
                length = int(length_raw)
            except ValueError:
                return None, "Invalid Content-Length header"
            if length < 0 or length > MAX_BODY_BYTES:
                return None, "Payload too large"
            if length == 0:
                return {}, None
            raw = self.rfile.read(length)
            try:
                parsed = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                return None, "Request body must be valid JSON"
            if not isinstance(parsed, dict):
                return None, "Request JSON payload must be an object"
            return parsed, None

        def _serve_static(self, rel_path: str) -> None:
            cleaned = unquote(rel_path).lstrip("/")
            if not cleaned:
                cleaned = "index.html"
            # Guard against directory traversal
            target = (static_dir / cleaned).resolve()
            root = static_dir.resolve()
            try:
                target.relative_to(root)
            except ValueError:
                self._send_error_json(HTTPStatus.FORBIDDEN, "Forbidden path")
                return

            if target.is_dir():
                target = target / "index.html"
            if not target.is_file():
                self._send_error_json(HTTPStatus.NOT_FOUND, "Resource not found")
                return

            content_type, _ = mimetypes.guess_type(str(target))
            if not content_type:
                content_type = "application/octet-stream"
            if content_type.startswith("text/") or content_type == "application/javascript":
                content_type += "; charset=utf-8"

            data = target.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "same-origin")
            self.end_headers()
            self.wfile.write(data)

        # ------------------------------------------------------------------
        # HTTP Verb Dispatchers
        # ------------------------------------------------------------------
        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            qs = parse_qs(parsed.query)

            try:
                if path == "/api/health":
                    self._send_json(HTTPStatus.OK, {
                        "status": "ok",
                        "service": __app_name__,
                        "version": __version__,
                        "db_path": str(db_path),
                    })
                    return

                if path == "/api/presets":
                    self._send_json(HTTPStatus.OK, {
                        "presets": SAMPLE_PRESETS,
                        "comorbidities": [
                            {"code": k, "label": v[0], "weight": v[1]}
                            for k, v in COMORBIDITY_OPTIONS.items()
                        ],
                        "esi_meta": ESI_META,
                    })
                    return

                if path == "/api/dashboard":
                    self._send_json(HTTPStatus.OK, get_dashboard_data(db_path=db_path))
                    return

                if path == "/api/metrics":
                    self._send_json(HTTPStatus.OK, get_validation_metrics(db_path=db_path))
                    return

                if path == "/api/export/csv":
                    csv_text = export_patients_csv(db_path=db_path)
                    body = csv_text.encode("utf-8-sig")
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", "text/csv; charset=utf-8")
                    self.send_header("Content-Disposition", 'attachment; filename="neurotriage_queue.csv"')
                    self.send_header("Content-Length", str(len(body)))
                    self._send_security_headers()
                    self.end_headers()
                    self.wfile.write(body)
                    return

                if path == "/api/patients":
                    esi_val: Optional[int] = None
                    if "esi" in qs and qs["esi"][0].strip().isdigit():
                        esi_val = int(qs["esi"][0].strip())
                    status_val = qs.get("status", [None])[0]
                    search_val = qs.get("search", [None])[0]
                    sort_val = qs.get("sort", ["priority"])[0]
                    patients = list_patients(
                        db_path=db_path,
                        esi=esi_val,
                        status=status_val,
                        search=search_val,
                        sort=sort_val,
                    )
                    self._send_json(HTTPStatus.OK, {"patients": patients, "count": len(patients)})
                    return

                match = _PATIENT_ITEM_RE.match(path)
                if match:
                    patient = get_patient(int(match.group(1)), db_path=db_path)
                    if not patient:
                        self._send_error_json(HTTPStatus.NOT_FOUND, "Patient not found")
                        return
                    self._send_json(HTTPStatus.OK, patient)
                    return

                if path.startswith("/api/"):
                    self._send_error_json(HTTPStatus.NOT_FOUND, f"API endpoint not found: {path}")
                    return

                self._serve_static(path)
            except ValueError as exc:
                self._send_error_json(HTTPStatus.BAD_REQUEST, str(exc))
            except Exception as exc:
                self.log_message("Internal error on GET %s: %r", path, exc)
                self._send_error_json(HTTPStatus.INTERNAL_SERVER_ERROR, "Internal server error")

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path

            payload, err = self._read_json_body()
            if err is not None:
                self._send_error_json(HTTPStatus.BAD_REQUEST, err)
                return

            try:
                if path == "/api/predict":
                    result = assess_patient(payload or {})
                    self._send_json(HTTPStatus.OK, result)
                    return

                if path == "/api/patients":
                    created = create_patient(payload or {}, db_path=db_path)
                    self._send_json(HTTPStatus.CREATED, created)
                    return

                m_vitals = _PATIENT_VITALS_RE.match(path)
                if m_vitals:
                    updated = add_vitals_reading(int(m_vitals.group(1)), payload or {}, db_path=db_path)
                    if not updated:
                        self._send_error_json(HTTPStatus.NOT_FOUND, "Patient not found")
                        return
                    self._send_json(HTTPStatus.CREATED, updated)
                    return

                m_override = _PATIENT_OVERRIDE_RE.match(path)
                if m_override:
                    updated = add_override(int(m_override.group(1)), payload or {}, db_path=db_path)
                    if not updated:
                        self._send_error_json(HTTPStatus.NOT_FOUND, "Patient not found")
                        return
                    self._send_json(HTTPStatus.CREATED, updated)
                    return

                self._send_error_json(HTTPStatus.NOT_FOUND, f"API endpoint not found: {path}")
            except ValueError as exc:
                self._send_error_json(HTTPStatus.BAD_REQUEST, str(exc))
            except Exception as exc:
                self.log_message("Internal error on POST %s: %r", path, exc)
                self._send_error_json(HTTPStatus.INTERNAL_SERVER_ERROR, "Internal server error")

        def do_PUT(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path

            match = _PATIENT_ITEM_RE.match(path)
            if not match:
                self._send_error_json(HTTPStatus.NOT_FOUND, f"API endpoint not found: {path}")
                return

            payload, err = self._read_json_body()
            if err is not None:
                self._send_error_json(HTTPStatus.BAD_REQUEST, err)
                return

            try:
                updated = update_patient(int(match.group(1)), payload or {}, db_path=db_path)
                if not updated:
                    self._send_error_json(HTTPStatus.NOT_FOUND, "Patient not found")
                    return
                self._send_json(HTTPStatus.OK, updated)
            except ValueError as exc:
                self._send_error_json(HTTPStatus.BAD_REQUEST, str(exc))
            except Exception as exc:
                self.log_message("Internal error on PUT %s: %r", path, exc)
                self._send_error_json(HTTPStatus.INTERNAL_SERVER_ERROR, "Internal server error")

        def do_DELETE(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path

            match = _PATIENT_ITEM_RE.match(path)
            if not match:
                self._send_error_json(HTTPStatus.NOT_FOUND, f"API endpoint not found: {path}")
                return

            try:
                deleted = delete_patient(int(match.group(1)), db_path=db_path)
                if not deleted:
                    self._send_error_json(HTTPStatus.NOT_FOUND, "Patient not found")
                    return
                self._send_json(HTTPStatus.OK, {"deleted": True, "id": int(match.group(1))})
            except Exception as exc:
                self.log_message("Internal error on DELETE %s: %r", path, exc)
                self._send_error_json(HTTPStatus.INTERNAL_SERVER_ERROR, "Internal server error")

    return NeuroTriageHandler


def create_server(
    host: str = "127.0.0.1",
    port: int = 8101,
    db_path: Path | str = DEFAULT_DB_PATH,
    seed: bool = True,
) -> ThreadingHTTPServer:
    resolved_db = Path(db_path)
    init_db(db_path=resolved_db, seed=seed)
    handler = make_handler(db_path=resolved_db, static_dir=STATIC_DIR)
    server = ThreadingHTTPServer((host, port), handler)
    server.daemon_threads = True
    return server


def main() -> None:
    parser = argparse.ArgumentParser(description="NeuroTriage AI — Clinical Triage Server")
    parser.add_argument(
        "--host",
        default=os.environ.get("HOST", "127.0.0.1"),
        help="Host interface to bind (default: 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("PORT", "8101")),
        help="Port to listen on (default: 8101 or PORT env var)",
    )
    args = parser.parse_args()

    server = create_server(host=args.host, port=args.port)
    actual_host, actual_port = server.server_address
    print(f"============================================================")
    print(f"  NeuroTriage AI v{__version__}")
    print(f"  Explainable Emergency Triage & Deterioration Predictor")
    print(f"  Listening on: http://{actual_host}:{actual_port}")
    print(f"  Database:     {DEFAULT_DB_PATH}")
    print(f"  Press Ctrl+C to stop.")
    print(f"============================================================", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down NeuroTriage AI cleanly...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
