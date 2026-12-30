"""Pure Python 3 stdlib HTTP server & REST API for ResumeLens NLP.

Default port: 8105 (configurable via --port or PORT environment variable).
Zero external dependencies required.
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
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

# Ensure package root is importable when executed directly as `python app/server.py`
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app import __title__, __version__
from app.db import (
    DEFAULT_DB_PATH,
    create_job,
    create_resume,
    delete_analysis,
    delete_job,
    delete_resume,
    get_analysis,
    get_dashboard_stats,
    get_job,
    get_resume,
    init_db,
    list_analyses,
    list_jobs,
    list_resumes,
    save_analysis,
    update_job,
    update_resume,
)
from app.engine import (
    analyze_resume_against_jd,
    get_taxonomy_summary,
    rank_candidates_for_jd,
)

STATIC_DIR = ROOT_DIR / "static"
MAX_BODY_BYTES = 2 * 1024 * 1024  # 2 MB payload guard

mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("image/svg+xml", ".svg")


def _csv_safe(value: Any) -> str:
    """Prevent CSV formula injection in spreadsheet tools."""
    s = str(value if value is not None else "")
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + s
    return s


def make_handler(db_path: Path | str = DEFAULT_DB_PATH):
    """Factory binding a specific SQLite DB path to the HTTP request handler."""

    class ResumeLensHandler(BaseHTTPRequestHandler):
        server_version = f"ResumeLensNLP/{__version__}"

        def log_message(self, format: str, *args: Any) -> None:
            # Keep logs concise & quiet during automated tests
            if os.environ.get("RESUMELENS_QUIET") == "1":
                return
            super().log_message(format, *args)

        def _send_security_headers(self) -> None:
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "same-origin")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self';",
            )

        def _send_json(self, payload: Any, status: int = 200) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self._send_security_headers()
            self.end_headers()
            self.wfile.write(body)

        def _send_error(self, message: str, status: int = 400) -> None:
            self._send_json({"error": message, "status": status}, status=status)

        def _read_json_body(self) -> dict[str, Any]:
            length_hdr = self.headers.get("Content-Length", "0")
            try:
                length = int(length_hdr)
            except ValueError as exc:
                raise ValueError("Invalid Content-Length header.") from exc
            if length < 0 or length > MAX_BODY_BYTES:
                raise ValueError("Request body exceeds 2 MB limit.")
            if length == 0:
                return {}
            raw = self.rfile.read(length)
            try:
                parsed = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ValueError("Invalid JSON payload.") from exc
            if not isinstance(parsed, dict):
                raise ValueError("JSON payload must be an object.")
            return parsed

        def _serve_static(self, rel_path: str) -> None:
            clean = unquote(rel_path).lstrip("/")
            if not clean:
                clean = "index.html"
            target = (STATIC_DIR / clean).resolve()
            try:
                target.relative_to(STATIC_DIR.resolve())
            except ValueError:
                self._send_error("Forbidden path.", status=403)
                return

            if not target.exists() or not target.is_file():
                # Fallback to index.html only for non-API, extensionless SPA routes
                if "." not in Path(clean).name:
                    index_file = STATIC_DIR / "index.html"
                    if index_file.exists():
                        data = index_file.read_bytes()
                        self.send_response(200)
                        self.send_header("Content-Type", "text/html; charset=utf-8")
                        self.send_header("Content-Length", str(len(data)))
                        self._send_security_headers()
                        self.end_headers()
                        self.wfile.write(data)
                        return
                self._send_error("File not found.", status=404)
                return

            ctype, _ = mimetypes.guess_type(str(target))
            if not ctype:
                ctype = "application/octet-stream"
            if ctype.startswith(("text/", "application/javascript")):
                ctype += "; charset=utf-8"

            data = target.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-cache")
            self._send_security_headers()
            self.end_headers()
            self.wfile.write(data)

        # ----------------- HTTP Verbs -----------------

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/") or "/"
            qs = parse_qs(parsed.query)

            try:
                if path == "/api/health":
                    self._send_json(
                        {
                            "status": "ok",
                            "service": __title__,
                            "version": __version__,
                            "taxonomy_skills": get_taxonomy_summary()["total_skills"],
                        }
                    )
                    return

                if path == "/api/dashboard":
                    stats = get_dashboard_stats(db_path=db_path)
                    stats["taxonomy"] = {
                        "total_skills": get_taxonomy_summary()["total_skills"],
                        "total_synonyms": get_taxonomy_summary()["total_synonyms"],
                        "category_count": get_taxonomy_summary()["category_count"],
                    }
                    self._send_json(stats)
                    return

                if path == "/api/taxonomy":
                    self._send_json(get_taxonomy_summary())
                    return

                if path == "/api/jobs":
                    self._send_json({"jobs": list_jobs(db_path=db_path)})
                    return

                m = re.fullmatch(r"/api/jobs/(\d+)", path)
                if m:
                    job = get_job(int(m.group(1)), db_path=db_path)
                    if not job:
                        self._send_error("Job description not found.", status=404)
                        return
                    self._send_json(job)
                    return

                if path == "/api/resumes":
                    self._send_json({"resumes": list_resumes(db_path=db_path)})
                    return

                m = re.fullmatch(r"/api/resumes/(\d+)", path)
                if m:
                    resume = get_resume(int(m.group(1)), db_path=db_path)
                    if not resume:
                        self._send_error("Resume not found.", status=404)
                        return
                    self._send_json(resume)
                    return

                m = re.fullmatch(r"/api/rank/(\d+)", path)
                if m:
                    job_id = int(m.group(1))
                    job = get_job(job_id, db_path=db_path)
                    if not job:
                        self._send_error("Job description not found.", status=404)
                        return
                    resumes = list_resumes(db_path=db_path)
                    self._send_json(rank_candidates_for_jd(job, resumes))
                    return

                if path == "/api/analyses":
                    job_filter = None
                    if "job_id" in qs:
                        try:
                            job_filter = int(qs["job_id"][0])
                        except ValueError:
                            self._send_error("Invalid job_id parameter.", status=400)
                            return
                    analyses = list_analyses(job_id=job_filter, db_path=db_path)
                    self._send_json({"analyses": analyses})
                    return

                m = re.fullmatch(r"/api/analyses/(\d+)", path)
                if m:
                    record = get_analysis(int(m.group(1)), db_path=db_path)
                    if not record:
                        self._send_error("Analysis record not found.", status=404)
                        return
                    self._send_json(record)
                    return

                if path == "/api/export/csv":
                    self._handle_export_csv(qs)
                    return

                if path.startswith("/api/"):
                    self._send_error("API endpoint not found.", status=404)
                    return

                self._serve_static(parsed.path)
            except Exception as exc:
                self._send_error(f"Internal server error: {exc}", status=500)

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/")
            try:
                body = self._read_json_body()
            except ValueError as exc:
                self._send_error(str(exc), status=400)
                return

            try:
                if path == "/api/jobs":
                    created = create_job(body, db_path=db_path)
                    self._send_json(created, status=201)
                    return

                if path == "/api/resumes":
                    created = create_resume(body, db_path=db_path)
                    self._send_json(created, status=201)
                    return

                if path == "/api/analyze":
                    self._handle_analyze(body)
                    return

                self._send_error("API endpoint not found.", status=404)
            except ValueError as exc:
                self._send_error(str(exc), status=400)
            except Exception as exc:
                self._send_error(f"Internal server error: {exc}", status=500)

        def do_PUT(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/")
            try:
                body = self._read_json_body()
            except ValueError as exc:
                self._send_error(str(exc), status=400)
                return

            try:
                m = re.fullmatch(r"/api/jobs/(\d+)", path)
                if m:
                    updated = update_job(int(m.group(1)), body, db_path=db_path)
                    if not updated:
                        self._send_error("Job description not found.", status=404)
                        return
                    self._send_json(updated)
                    return

                m = re.fullmatch(r"/api/resumes/(\d+)", path)
                if m:
                    updated = update_resume(int(m.group(1)), body, db_path=db_path)
                    if not updated:
                        self._send_error("Resume not found.", status=404)
                        return
                    self._send_json(updated)
                    return

                self._send_error("API endpoint not found.", status=404)
            except ValueError as exc:
                self._send_error(str(exc), status=400)
            except Exception as exc:
                self._send_error(f"Internal server error: {exc}", status=500)

        def do_DELETE(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/")
            try:
                m = re.fullmatch(r"/api/jobs/(\d+)", path)
                if m:
                    if not delete_job(int(m.group(1)), db_path=db_path):
                        self._send_error("Job description not found.", status=404)
                        return
                    self._send_json({"deleted": True, "id": int(m.group(1))})
                    return

                m = re.fullmatch(r"/api/resumes/(\d+)", path)
                if m:
                    if not delete_resume(int(m.group(1)), db_path=db_path):
                        self._send_error("Resume not found.", status=404)
                        return
                    self._send_json({"deleted": True, "id": int(m.group(1))})
                    return

                m = re.fullmatch(r"/api/analyses/(\d+)", path)
                if m:
                    if not delete_analysis(int(m.group(1)), db_path=db_path):
                        self._send_error("Analysis record not found.", status=404)
                        return
                    self._send_json({"deleted": True, "id": int(m.group(1))})
                    return

                self._send_error("API endpoint not found.", status=404)
            except Exception as exc:
                self._send_error(f"Internal server error: {exc}", status=500)

        # ----------------- Specialized Handlers -----------------

        def _handle_analyze(self, body: dict[str, Any]) -> None:
            resume_id = body.get("resume_id")
            job_id = body.get("job_id")
            resume_text = str(body.get("resume_text", "") or "").strip()
            job_text = str(body.get("job_text", "") or "").strip()
            candidate_name = str(body.get("candidate_name", "") or "").strip()
            job_title = str(body.get("job_title", "") or "").strip()
            save_flag = bool(body.get("save", False))

            parsed_resume_id: int | None = None
            parsed_job_id: int | None = None

            if resume_id is not None and str(resume_id).strip() != "":
                try:
                    parsed_resume_id = int(resume_id)
                except ValueError:
                    self._send_error("Invalid resume_id.", status=400)
                    return
                res_rec = get_resume(parsed_resume_id, db_path=db_path)
                if not res_rec:
                    self._send_error("Selected resume not found.", status=404)
                    return
                if not resume_text:
                    resume_text = res_rec["content"]
                if not candidate_name:
                    candidate_name = res_rec["candidate_name"]

            if job_id is not None and str(job_id).strip() != "":
                try:
                    parsed_job_id = int(job_id)
                except ValueError:
                    self._send_error("Invalid job_id.", status=400)
                    return
                job_rec = get_job(parsed_job_id, db_path=db_path)
                if not job_rec:
                    self._send_error("Selected job description not found.", status=404)
                    return
                if not job_text:
                    job_text = f"{job_rec['title']}\n{job_rec['description']}"
                if not job_title:
                    job_title = job_rec["title"]

            if not resume_text or len(resume_text) < 20:
                self._send_error("Please provide resume text (at least 20 characters).", status=400)
                return
            if not job_text or len(job_text) < 20:
                self._send_error("Please provide a job description (at least 20 characters).", status=400)
                return

            # Build real IDF background corpus from stored JDs & resumes
            bg_corpus: list[str] = []
            for r in list_resumes(db_path=db_path):
                if r["id"] != parsed_resume_id:
                    bg_corpus.append(r["content"])
            for j in list_jobs(db_path=db_path):
                if j["id"] != parsed_job_id:
                    bg_corpus.append(f"{j['title']}\n{j['description']}")

            result = analyze_resume_against_jd(
                resume_text,
                job_text,
                job_title=job_title or "Custom Role",
                candidate_name=candidate_name or "Candidate",
                background_corpus=bg_corpus,
            )

            saved_id: int | None = None
            if save_flag:
                saved = save_analysis(
                    result,
                    resume_id=parsed_resume_id,
                    job_id=parsed_job_id,
                    db_path=db_path,
                )
                saved_id = saved["id"]

            result["saved_id"] = saved_id
            self._send_json(result, status=200)

        def _handle_export_csv(self, qs: dict[str, list[str]]) -> None:
            job_filter = None
            if "job_id" in qs and qs["job_id"][0].strip():
                try:
                    job_filter = int(qs["job_id"][0])
                except ValueError:
                    self._send_error("Invalid job_id parameter.", status=400)
                    return

            rows = list_analyses(limit=1000, job_id=job_filter, db_path=db_path)
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(
                [
                    "Analysis ID",
                    "Candidate Name",
                    "Job Title",
                    "Composite Score (%)",
                    "Match Tier",
                    "Skill Coverage (%)",
                    "TF-IDF Similarity (%)",
                    "ATS Readiness (%)",
                    "STAR Impact (%)",
                    "Matched Skills",
                    "Missing Skills",
                    "Created At (UTC)",
                ]
            )
            for r in rows:
                writer.writerow(
                    [
                        r["id"],
                        _csv_safe(r["candidate_name"]),
                        _csv_safe(r["job_title"]),
                        r["composite_score"],
                        _csv_safe(r["match_tier"]),
                        r["skill_coverage"],
                        r["tfidf_similarity"],
                        r["ats_score"],
                        r["star_score"],
                        r["matched_count"],
                        r["missing_count"],
                        r["created_at"],
                    ]
                )

            payload = buf.getvalue().encode("utf-8-sig")
            filename = f"resumelens_analyses{'_job_' + str(job_filter) if job_filter else ''}.csv"
            self.send_response(200)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.send_header("Content-Length", str(len(payload)))
            self._send_security_headers()
            self.end_headers()
            self.wfile.write(payload)

    return ResumeLensHandler


def create_server(
    host: str = "127.0.0.1",
    port: int = 8105,
    db_path: Path | str = DEFAULT_DB_PATH,
    *,
    seed: bool = True,
) -> ThreadingHTTPServer:
    init_db(db_path=db_path, seed=seed)
    return ThreadingHTTPServer((host, port), make_handler(db_path=db_path))


def main() -> None:
    parser = argparse.ArgumentParser(description="ResumeLens NLP HTTP Server")
    parser.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"), help="Bind host (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8105")), help="Bind port (default 8105)")
    parser.add_argument("--db", default=os.environ.get("RESUMELENS_DB", str(DEFAULT_DB_PATH)), help="SQLite DB path")
    args = parser.parse_args()

    server = create_server(host=args.host, port=args.port, db_path=args.db, seed=True)
    host, port = server.server_address[:2]
    print(f"{__title__} v{__version__} running at http://{host}:{port}")
    print(f"Database: {Path(args.db).resolve()}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down gracefully...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
