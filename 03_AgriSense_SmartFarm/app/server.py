"""Zero-dependency HTTP/REST server for AgriSense SmartFarm.

Usage:
    python -m app.server --port 8103
    PORT=8103 python app/server.py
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

# Ensure package import works whether invoked via `python app/server.py` or `python -m app.server`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import __app_name__, __version__
from app.db import (
    create_plot,
    delete_plot,
    get_dashboard_summary,
    get_plot,
    get_price_overrides,
    init_db,
    list_market_prices,
    list_plots,
    log_irrigation,
    update_plot,
)
from app.engine import (
    FEATURE_META,
    SOIL_PRESETS,
    SYMPTOM_CATALOG,
    calculate_fertilizer,
    calculate_irrigation,
    list_crops,
    recommend_crops,
    triage_disease,
)

STATIC_DIR = PROJECT_ROOT / "static"
MAX_BODY_BYTES = 1 * 1024 * 1024  # 1 MB guard

PLOT_ID_RE = re.compile(r"^/api/plots/(\d+)$")


def _csv_safe(value: Any) -> Any:
    if isinstance(value, (int, float)):
        return value
    s = "" if value is None else str(value)
    return "'" + s if s.startswith(("=", "+", "-", "@", "\t", "\r")) else s


def _safe_static_path(rel_path: str) -> Path | None:
    cleaned = rel_path.lstrip("/").split("?")[0].split("#")[0]
    if not cleaned:
        cleaned = "index.html"
    if cleaned.startswith("static/"):
        cleaned = cleaned[len("static/"):]
    candidate = (STATIC_DIR / cleaned).resolve()
    try:
        candidate.relative_to(STATIC_DIR.resolve())
    except ValueError:
        return None
    if not candidate.is_file():
        return None
    return candidate


class AgriSenseHandler(BaseHTTPRequestHandler):
    server_version = f"AgriSense/{__version__}"

    def log_message(self, format: str, *args: Any) -> None:
        if os.environ.get("AGRISENSE_QUIET_LOGS") == "1":
            return
        super().log_message(format, *args)

    def _add_security_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self';",
        )

    def _send_json(self, status: int, data: Any) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self._add_security_headers()
        self.end_headers()
        self.wfile.write(body)

    def _send_bytes(self, status: int, body: bytes, content_type: str, filename: str | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self._add_security_headers()
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> dict[str, Any]:
        length_header = self.headers.get("Content-Length", "0")
        try:
            length = int(length_header)
        except ValueError as exc:
            raise ValueError("Invalid Content-Length header.") from exc
        if length < 0 or length > MAX_BODY_BYTES:
            raise ValueError("Request payload exceeds allowed limit (1 MB).")
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("Malformed JSON request body.") from exc
        if not isinstance(parsed, dict):
            raise ValueError("JSON body must be an object.")
        return parsed

    @property
    def db_path(self) -> Path | None:
        return getattr(self.server, "db_path", None)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        try:
            if path == "/api/health":
                self._send_json(HTTPStatus.OK, {
                    "status": "ok",
                    "app": __app_name__,
                    "version": __version__,
                    "offline_ready": True,
                })
                return

            if path == "/api/dashboard":
                self._send_json(HTTPStatus.OK, get_dashboard_summary(self.db_path))
                return

            if path == "/api/crops":
                self._send_json(HTTPStatus.OK, {
                    "crops": list_crops(),
                    "features": FEATURE_META,
                    "presets": SOIL_PRESETS,
                })
                return

            if path == "/api/presets":
                self._send_json(HTTPStatus.OK, {"presets": SOIL_PRESETS})
                return

            if path == "/api/symptoms":
                self._send_json(HTTPStatus.OK, {"symptoms": SYMPTOM_CATALOG})
                return

            if path == "/api/market-prices":
                self._send_json(HTTPStatus.OK, {"prices": list_market_prices(self.db_path)})
                return

            if path == "/api/plots":
                search = qs.get("search", [""])[0]
                region = qs.get("region", [""])[0]
                plots = list_plots(self.db_path, search=search, region=region)
                self._send_json(HTTPStatus.OK, {"plots": plots, "count": len(plots)})
                return

            m = PLOT_ID_RE.match(path)
            if m:
                plot_id = int(m.group(1))
                plot = get_plot(plot_id, self.db_path)
                if not plot:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Plot #{plot_id} not found."})
                    return
                self._send_json(HTTPStatus.OK, plot)
                return

            if path == "/api/export/csv":
                plots = list_plots(self.db_path)
                buf = io.StringIO()
                writer = csv.writer(buf)
                writer.writerow([
                    "ID", "Plot Name", "Farmer", "Region", "Soil Type", "Area (acres)",
                    "N (kg/ha)", "P (kg/ha)", "K (kg/ha)", "Temperature (C)",
                    "Humidity (%)", "pH", "Rainfall (mm)", "Recommended Crop",
                    "Confidence (%)", "Expected Yield (t/ha)", "Est Net Profit (INR/ha)",
                    "Notes", "Updated At",
                ])
                for p in plots:
                    writer.writerow([
                        p["id"], _csv_safe(p["plot_name"]), _csv_safe(p["farmer_name"]), _csv_safe(p["region"]), _csv_safe(p["soil_type"]),
                        p["area_acres"], p["N"], p["P"], p["K"], p["temperature"],
                        p["humidity"], p["ph"], p["rainfall"], _csv_safe(p["recommended_crop"]),
                        p["confidence_pct"], p["expected_yield_t_ha"], p["est_net_profit_ha"],
                        _csv_safe(p["notes"]), _csv_safe(p["updated_at"]),
                    ])
                csv_bytes = buf.getvalue().encode("utf-8-sig")
                self._send_bytes(
                    HTTPStatus.OK,
                    csv_bytes,
                    "text/csv; charset=utf-8",
                    filename="agrisense_farm_plots.csv",
                )
                return

            if path.startswith("/api/"):
                self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown API endpoint: {path}"})
                return

            # Static files
            if ".." in path or "%2e" in path.lower():
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Static asset not found."})
                return
            static_file = _safe_static_path(path)
            if static_file is None:
                # Reject traversal or missing explicit assets cleanly
                if "." in Path(path).name:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Static asset not found."})
                    return
                static_file = _safe_static_path("index.html")
            if static_file is None:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Frontend assets missing."})
                return

            content_type, _ = mimetypes.guess_type(str(static_file))
            if not content_type:
                content_type = "application/octet-stream"
            if content_type.startswith("text/") or content_type in ("application/javascript", "application/json"):
                content_type += "; charset=utf-8"
            self._send_bytes(HTTPStatus.OK, static_file.read_bytes(), content_type)
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except Exception as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"Server error: {exc}"})

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        try:
            payload = self._read_json_body()

            if path == "/api/recommend":
                top_k = int(payload.get("top_k", 5))
                area_ha = float(payload.get("area_ha", 1.0))
                prices = get_price_overrides(self.db_path)
                result = recommend_crops(payload, top_k=top_k, price_overrides=prices, area_ha=area_ha)
                self._send_json(HTTPStatus.OK, result)
                return

            if path == "/api/fertilizer":
                result = calculate_fertilizer(
                    crop_name=str(payload.get("crop", "rice")),
                    n_current=float(payload.get("N", payload.get("n_current", 0))),
                    p_current=float(payload.get("P", payload.get("p_current", 0))),
                    k_current=float(payload.get("K", payload.get("k_current", 0))),
                    area=float(payload.get("area", 1.0)),
                    area_unit=str(payload.get("area_unit", "ha")),
                )
                self._send_json(HTTPStatus.OK, result)
                return

            if path == "/api/irrigation":
                result = calculate_irrigation(
                    temp_min=float(payload.get("temp_min", 20)),
                    temp_max=float(payload.get("temp_max", 32)),
                    humidity=float(payload.get("humidity", 60)),
                    rainfall_daily_mm=float(payload.get("rainfall", payload.get("rainfall_daily_mm", 0))),
                    crop_name=str(payload.get("crop", "rice")),
                    stage=str(payload.get("stage", "mid")),
                    latitude_deg=float(payload.get("latitude", 18.5)),
                    day_of_year=int(payload.get("day_of_year", 165)),
                    area_acres=float(payload.get("area_acres", 1.0)),
                )
                if payload.get("save_log"):
                    log_row = log_irrigation(
                        {
                            "plot_id": payload.get("plot_id"),
                            "crop_name": result["crop"]["name"],
                            "et0_mm": result["et0_mm_day"],
                            "etc_mm": result["etc_mm_day"],
                            "rain_mm": result["inputs"]["rainfall_daily_mm"],
                            "net_irr_mm": result["net_irrigation_mm_day"],
                            "liters_applied": result["total_liters_for_area_day"],
                            "method": result["method_recommended"],
                        },
                        self.db_path,
                    )
                    result["saved_log"] = log_row
                self._send_json(HTTPStatus.OK, result)
                return

            if path == "/api/disease":
                symptoms = payload.get("symptoms", [])
                if not isinstance(symptoms, list):
                    raise ValueError("'symptoms' must be a list of symptom IDs.")
                result = triage_disease(
                    crop_name=str(payload.get("crop", "rice")),
                    symptoms=symptoms,
                    humidity=float(payload.get("humidity", 65)),
                    temperature=float(payload.get("temperature", 25)),
                )
                self._send_json(HTTPStatus.OK, result)
                return

            if path == "/api/plots":
                created = create_plot(payload, self.db_path)
                self._send_json(HTTPStatus.CREATED, created)
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown API endpoint: {path}"})
        except (ValueError, KeyError, TypeError) as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except Exception as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"Server error: {exc}"})

    def do_PUT(self) -> None:
        path = urlparse(self.path).path
        m = PLOT_ID_RE.match(path)
        if not m:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown PUT endpoint: {path}"})
            return
        try:
            plot_id = int(m.group(1))
            payload = self._read_json_body()
            updated = update_plot(plot_id, payload, self.db_path)
            if not updated:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Plot #{plot_id} not found."})
                return
            self._send_json(HTTPStatus.OK, updated)
        except (ValueError, KeyError, TypeError) as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except Exception as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"Server error: {exc}"})

    def do_DELETE(self) -> None:
        path = urlparse(self.path).path
        m = PLOT_ID_RE.match(path)
        if not m:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown DELETE endpoint: {path}"})
            return
        try:
            plot_id = int(m.group(1))
            deleted = delete_plot(plot_id, self.db_path)
            if not deleted:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Plot #{plot_id} not found."})
                return
            self._send_json(HTTPStatus.OK, {"deleted": True, "id": plot_id})
        except Exception as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"Server error: {exc}"})


class AgriSenseHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True

    def __init__(self, server_address: tuple[str, int], handler_class: type[BaseHTTPRequestHandler], db_path: Path | None = None):
        self.db_path = db_path
        super().__init__(server_address, handler_class)


def create_server(host: str = "127.0.0.1", port: int = 8103, db_path: str | Path | None = None) -> AgriSenseHTTPServer:
    resolved_db = init_db(db_path)
    return AgriSenseHTTPServer((host, port), AgriSenseHandler, db_path=resolved_db)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="AgriSense SmartFarm HTTP Server")
    parser.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"), help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8103")), help="Bind port (default: 8103)")
    args = parser.parse_args(argv)

    server = create_server(host=args.host, port=args.port)
    bound_host, bound_port = server.server_address[:2]
    print(f"🌱 {__app_name__} v{__version__} running at http://{bound_host}:{bound_port}")
    print(f"   SQLite DB: {server.db_path}")
    print("   Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down AgriSense SmartFarm...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
