"""Pure Python 3 stdlib HTTP server & REST API for FinShield FraudAI.

Default port: 8104 (override with --port or PORT env var).
Zero external pip dependencies. Safe static file serving with path-traversal protection.
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

# Ensure package import works whether invoked via `python app/server.py` or `python -m app.server`
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app import __app_name__, __version__, db
from app.engine import (
    LOCATION_PRESETS,
    MCC_CATALOG,
    SCENARIO_PRESETS,
    evaluate_model,
    parse_iso_timestamp,
    score_transaction,
)

STATIC_DIR = ROOT_DIR / "static"
MAX_BODY_BYTES = 1_048_576  # 1 MiB

TX_ITEM_RE = re.compile(r"^/api/transactions/([A-Za-z0-9_-]+)$")
TX_REVIEW_RE = re.compile(r"^/api/transactions/([A-Za-z0-9_-]+)/review$")


class FinShieldHandler(BaseHTTPRequestHandler):
    """REST API + static SPA request handler."""

    server_version = f"FinShieldFraudAI/{__version__}"
    db_path: Path = db.DEFAULT_DB_PATH

    def log_message(self, format: str, *args: Any) -> None:
        if os.environ.get("FINSHIELD_QUIET") == "1":
            return
        super().log_message(format, *args)

    def _set_security_headers(self, is_api: bool = False) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        if is_api:
            self.send_header("Cache-Control", "no-store")
        else:
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'",
            )

    def _send_json(self, payload: Any, status: int = 200) -> None:
        body = json.dumps(payload, indent=None, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._set_security_headers(is_api=True)
        self.end_headers()
        self.wfile.write(body)

    def _send_error_json(self, status: int, message: str) -> None:
        self._send_json({"error": message, "status": status}, status=status)

    def _read_json_body(self) -> dict[str, Any]:
        length_raw = self.headers.get("Content-Length")
        if not length_raw:
            return {}
        try:
            length = int(length_raw)
        except ValueError:
            raise ValueError("Invalid Content-Length header")
        if length < 0 or length > MAX_BODY_BYTES:
            raise ValueError("Request body exceeds size limit")
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"Malformed JSON body: {exc}") from exc
        if not isinstance(data, dict):
            raise ValueError("JSON body must be an object")
        return data

    def _serve_static(self, rel_path: str) -> None:
        cleaned = unquote(rel_path).lstrip("/")
        if not cleaned or cleaned == "index.html":
            cleaned = "index.html"
        target = (STATIC_DIR / cleaned).resolve()
        static_root = STATIC_DIR.resolve()
        try:
            target.relative_to(static_root)
        except ValueError:
            self._send_error_json(HTTPStatus.FORBIDDEN, "Forbidden path")
            return

        if not target.is_file():
            if not Path(cleaned).suffix and (STATIC_DIR / "index.html").is_file():
                target = (STATIC_DIR / "index.html").resolve()
            else:
                self._send_error_json(HTTPStatus.NOT_FOUND, "Resource not found")
                return

        mime_type, _ = mimetypes.guess_type(str(target))
        if target.suffix == ".js":
            mime_type = "application/javascript"
        elif target.suffix == ".css":
            mime_type = "text/css"
        elif target.suffix == ".svg":
            mime_type = "image/svg+xml"
        content = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", f"{mime_type or 'application/octet-stream'}; charset=utf-8" if (mime_type or "").startswith(("text/", "application/javascript")) else (mime_type or "application/octet-stream"))
        self.send_header("Content-Length", str(len(content)))
        self._set_security_headers(is_api=False)
        self.end_headers()
        self.wfile.write(content)

    def _prepare_score_payload(self, body: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
        customer_id = str(body.get("customer_id", "")).strip()
        customer = db.get_customer(customer_id, self.db_path)
        if not customer:
            raise ValueError(f"Unknown customer_id: {customer_id or '(empty)'}")

        history = db.get_recent_customer_txns(customer_id, self.db_path)
        ts_val = body.get("timestamp")
        if not ts_val:
            offset_min = body.get("offset_minutes")
            if offset_min is not None and history:
                last_ts = parse_iso_timestamp(history[-1]["timestamp"])
                ts_val = (last_ts + timedelta(minutes=float(offset_min))).isoformat().replace("+00:00", "Z")
            else:
                ts_val = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

        payload = {**body, "timestamp": ts_val}
        return payload, customer

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        try:
            if path == "/api/health":
                tx_count = len(db.list_transactions(self.db_path, limit=1000))
                cust_count = len(db.list_customers(self.db_path))
                self._send_json({
                    "status": "ok",
                    "app": __app_name__,
                    "version": __version__,
                    "customers": cust_count,
                    "transactions": tx_count,
                    "db_path": str(self.db_path.name),
                    "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                })
                return

            if path == "/api/presets":
                self._send_json({
                    "locations": LOCATION_PRESETS,
                    "mcc_catalog": MCC_CATALOG,
                    "scenarios": SCENARIO_PRESETS,
                })
                return

            if path == "/api/dashboard":
                self._send_json(db.get_dashboard_stats(self.db_path))
                return

            if path == "/api/customers":
                self._send_json({"customers": db.list_customers(self.db_path)})
                return

            if path == "/api/transactions":
                q = query.get("q", [""])[0]
                tier = query.get("tier", [""])[0]
                status = query.get("status", [""])[0]
                customer_id = query.get("customer_id", [""])[0]
                label = query.get("label", [""])[0]
                limit_raw = query.get("limit", ["200"])[0]
                limit = int(limit_raw) if limit_raw.isdigit() else 200
                txns = db.list_transactions(
                    self.db_path, q=q, tier=tier, status=status,
                    customer_id=customer_id, label=label, limit=limit,
                )
                self._send_json({"transactions": txns, "count": len(txns)})
                return

            match_tx = TX_ITEM_RE.match(path)
            if match_tx:
                tx = db.get_transaction(match_tx.group(1), self.db_path)
                if not tx:
                    self._send_error_json(HTTPStatus.NOT_FOUND, "Transaction not found")
                    return
                self._send_json({"transaction": tx})
                return

            if path == "/api/evaluate":
                threshold_raw = query.get("threshold", ["55"])[0]
                friction_raw = query.get("friction", ["350"])[0]
                try:
                    threshold = float(threshold_raw)
                except ValueError:
                    raise ValueError("threshold must be numeric (0-100)")
                try:
                    friction = float(friction_raw)
                except ValueError:
                    raise ValueError("friction must be numeric (>=0)")
                txns = db.list_transactions(self.db_path, limit=1000)
                self._send_json(evaluate_model(txns, threshold=threshold, avg_fp_friction_inr=friction))
                return

            if path == "/api/export/csv":
                csv_data = db.export_transactions_csv(self.db_path).encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/csv; charset=utf-8")
                self.send_header("Content-Disposition", 'attachment; filename="finshield_fraud_audit.csv"')
                self.send_header("Content-Length", str(len(csv_data)))
                self._set_security_headers(is_api=True)
                self.end_headers()
                self.wfile.write(csv_data)
                return

            if path.startswith("/api/"):
                self._send_error_json(HTTPStatus.NOT_FOUND, f"Unknown API endpoint: {path}")
                return

            self._serve_static(path)
        except ValueError as exc:
            self._send_error_json(HTTPStatus.BAD_REQUEST, str(exc))
        except Exception as exc:  # pragma: no cover
            self._send_error_json(HTTPStatus.INTERNAL_SERVER_ERROR, f"Internal error: {exc}")

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json_body()

            if path == "/api/score":
                payload, customer = self._prepare_score_payload(body)
                history = db.get_recent_customer_txns(customer["id"], self.db_path)
                result = score_transaction(payload, customer, history)
                result["customer"] = {
                    "id": customer["id"],
                    "full_name": customer["full_name"],
                    "home_city": customer["home_city"],
                    "median_amount": customer["median_amount"],
                    "mad_amount": customer["mad_amount"],
                }
                result["evaluated_timestamp"] = payload["timestamp"]
                self._send_json(result)
                return

            if path == "/api/transactions":
                payload, _customer = self._prepare_score_payload(body)
                created = db.create_transaction(payload, self.db_path)
                self._send_json({"transaction": created}, status=HTTPStatus.CREATED)
                return

            match_review = TX_REVIEW_RE.match(path)
            if match_review:
                tx_id = match_review.group(1)
                action = str(body.get("action", "")).strip()
                notes = str(body.get("notes", ""))
                lbl = body.get("is_fraud_label")
                parsed_lbl = int(lbl) if lbl in (0, 1, "0", "1") else None
                updated = db.review_transaction(tx_id, action, notes=notes, is_fraud_label=parsed_lbl, db_path=self.db_path)
                if not updated:
                    self._send_error_json(HTTPStatus.NOT_FOUND, "Transaction not found")
                    return
                self._send_json({"transaction": updated})
                return

            self._send_error_json(HTTPStatus.NOT_FOUND, f"Unknown API endpoint: {path}")
        except ValueError as exc:
            self._send_error_json(HTTPStatus.BAD_REQUEST, str(exc))
        except Exception as exc:  # pragma: no cover
            self._send_error_json(HTTPStatus.INTERNAL_SERVER_ERROR, f"Internal error: {exc}")

    def do_DELETE(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        match_tx = TX_ITEM_RE.match(parsed.path)
        if not match_tx:
            self._send_error_json(HTTPStatus.NOT_FOUND, "Resource not found")
            return
        tx_id = match_tx.group(1)
        deleted = db.delete_transaction(tx_id, self.db_path)
        if not deleted:
            self._send_error_json(HTTPStatus.NOT_FOUND, "Transaction not found")
            return
        self._send_json({"deleted": True, "id": tx_id})


def create_server(host: str = "127.0.0.1", port: int = 8104, db_path: Path | str | None = None) -> ThreadingHTTPServer:
    resolved_db = Path(db_path) if db_path else Path(os.environ.get("FINSHIELD_DB", db.DEFAULT_DB_PATH))
    db.init_db(resolved_db, seed_if_empty=True)

    class BoundHandler(FinShieldHandler):
        pass

    BoundHandler.db_path = resolved_db
    return ThreadingHTTPServer((host, port), BoundHandler)


def main() -> None:
    parser = argparse.ArgumentParser(description="FinShield FraudAI HTTP Server")
    parser.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"), help="Bind host")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8104")), help="Bind port (default 8104)")
    parser.add_argument("--db", default=None, help="Path to SQLite database file")
    args = parser.parse_args()

    server = create_server(host=args.host, port=args.port, db_path=args.db)
    actual_host, actual_port = server.server_address[:2]
    print(f"FinShield FraudAI v{__version__} listening on http://{actual_host}:{actual_port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down FinShield FraudAI...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
