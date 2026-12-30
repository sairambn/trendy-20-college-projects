"""SQLite storage layer for PhishGuard XAI (`data/phishguard.db`).

Automatically initializes schema and seeds 16 labeled phishing/benign URL & email/SMS
benchmark scans plus default allowlist/blocklist rules on first startup.
"""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator

from app import engine

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "phishguard.db"

# 16 curated labeled benchmark cases (8 phishing/smishing, 8 benign)
SEED_BENCHMARKS: list[dict[str, Any]] = [
    # --- Phishing URLs (5) ---
    {
        "kind": "url",
        "label": "phishing",
        "days_ago": 9,
        "url": "https://p\u0430yp\u0430l.com/signin/verify-account",
        "note": "Cyrillic homograph spoofing PayPal",
    },
    {
        "kind": "url",
        "label": "phishing",
        "days_ago": 8,
        "url": "http://sbi-kyc-verify.xyz/netbanking/otp-update?session=98a7f6c5d4e3&ref=urgent",
        "note": "SBI typosquat with risky .xyz TLD and KYC lure",
    },
    {
        "kind": "url",
        "label": "phishing",
        "days_ago": 7,
        "url": "https://xn--pple-43d.com/icloud/unlock-password",
        "note": "Punycode homograph targeting Apple ID",
    },
    {
        "kind": "url",
        "label": "phishing",
        "days_ago": 5,
        "url": "http://198.51.100.42:8080/secure/login@paypal-verify.com//redirect?u=%68%74%74%70%3a%2f%2fevil.tk",
        "note": "Raw IP host + non-standard port + @ redirect + percent encoding",
    },
    {
        "kind": "url",
        "label": "phishing",
        "days_ago": 3,
        "url": "http://x9k2m7q4z1w8v3b5.top/auth/login/microsoft/confirm?a=1&b=2&c=3&d=4&e=5",
        "note": "High-entropy DGA domain impersonating Microsoft on .top TLD",
    },
    # --- Benign URLs (5) ---
    {
        "kind": "url",
        "label": "benign",
        "days_ago": 9,
        "url": "https://github.com/python/cpython",
        "note": "Legitimate GitHub repository",
    },
    {
        "kind": "url",
        "label": "benign",
        "days_ago": 7,
        "url": "https://www.google.com/search?q=shannon+entropy+formula",
        "note": "Legitimate Google search query",
    },
    {
        "kind": "url",
        "label": "benign",
        "days_ago": 6,
        "url": "https://www.hdfcbank.com/personal/ways-to-bank/online-banking",
        "note": "Official HDFC Bank informational portal",
    },
    {
        "kind": "url",
        "label": "benign",
        "days_ago": 4,
        "url": "https://docs.python.org/3/library/sqlite3.html",
        "note": "Official Python standard library docs",
    },
    {
        "kind": "url",
        "label": "benign",
        "days_ago": 2,
        "url": "https://en.wikipedia.org/wiki/IDN_homograph_attack",
        "note": "Wikipedia educational article",
    },
    # --- Phishing Emails / Smishing (3) ---
    {
        "kind": "email",
        "channel": "email",
        "label": "phishing",
        "days_ago": 6,
        "sender": "PayPal Security <alerts@paypa1-support.xyz>",
        "reply_to": "recover@mail-bounce.top",
        "subject": "Final Warning: Your PayPal Account Has Been Suspended",
        "body": (
            "Dear Customer, we detected unauthorized login attempts. Your account will be suspended "
            "within 24 hours unless you verify your account and confirm your password at "
            "http://paypa1-support.xyz/secure/login?id=891234 immediately. Attached: statement.zip"
        ),
    },
    {
        "kind": "email",
        "channel": "sms",
        "label": "phishing",
        "days_ago": 4,
        "sender": "HDFC-ALERT <notify@hdfc-kyc-alert.click>",
        "reply_to": "",
        "subject": "Urgent KYC Update Required",
        "body": (
            "URGENT: Your HDFC bank account will be permanently blocked within 24 hours. "
            "Complete KYC update and share OTP + PAN card details now: http://hdfc-kyc-update.top/verify"
        ),
    },
    {
        "kind": "email",
        "channel": "email",
        "label": "phishing",
        "days_ago": 1,
        "sender": "Microsoft 365 Admin <admin@m1crosoft-security.tk>",
        "reply_to": "harvest@drop-box-mail.ru",
        "subject": "Immediate Action Required: Password Expires Today",
        "body": (
            "Your corporate mailbox expires today. Act immediately to avoid suspension. "
            "Enter your password to keep your messages: http://login.microsoft.verify-portal.tk/signin"
        ),
    },
    # --- Benign Emails (3) ---
    {
        "kind": "email",
        "channel": "email",
        "label": "benign",
        "days_ago": 8,
        "sender": "GitHub <noreply@github.com>",
        "reply_to": "noreply@github.com",
        "subject": "[cpython] Pull request merged: improve docs wording",
        "body": (
            "Hi team, the pull request #1234 has been merged into main branch. "
            "View the diff anytime at https://github.com/python/cpython/pulls."
        ),
    },
    {
        "kind": "email",
        "channel": "email",
        "label": "benign",
        "days_ago": 3,
        "sender": "Department Chair <chair@university.edu>",
        "reply_to": "chair@university.edu",
        "subject": "Final-Year Project Viva Schedule — Semester 8",
        "body": (
            "Hello students, please bring your printed project report and live demonstration laptop "
            "to Seminar Hall B at 10:00 AM on Monday. No links or uploads are required."
        ),
    },
    {
        "kind": "email",
        "channel": "email",
        "label": "benign",
        "days_ago": 0,
        "sender": "Google Calendar <calendar-notification@google.com>",
        "reply_to": "calendar-notification@google.com",
        "subject": "Reminder: Weekly Cyber SOC Study Group at 4:00 PM",
        "body": (
            "This is a friendly reminder for your scheduled study group meeting in Lab 3. "
            "Agenda: review Shannon entropy thresholds and confusion matrix interpretation."
        ),
    },
]

SEED_RULES: list[dict[str, str]] = [
    {
        "rule_type": "allow",
        "pattern": "github.com",
        "match_mode": "domain",
        "note": "Trusted source-code hosting platform",
    },
    {
        "rule_type": "allow",
        "pattern": "google.com",
        "match_mode": "domain",
        "note": "Verified Google corporate domain",
    },
    {
        "rule_type": "block",
        "pattern": "sbi-kyc-verify.xyz",
        "match_mode": "domain",
        "note": "Known active Indian banking KYC phishing campaign",
    },
    {
        "rule_type": "block",
        "pattern": "login-secure-update.tk",
        "match_mode": "domain",
        "note": "Confirmed credential harvesting infrastructure",
    },
]


def _utc_iso(days_ago: int = 0, hour_offset: int = 0) -> str:
    dt = datetime.now(timezone.utc) - timedelta(days=days_ago, hours=hour_offset)
    return dt.replace(microsecond=0).isoformat()


class PhishGuardDB:
    """Thread-safe SQLite repository using fresh per-call connections (WAL mode)."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        env_path = os.environ.get("PHISHGUARD_DB_PATH")
        self.db_path = Path(db_path or env_path or DEFAULT_DB_PATH)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()
        self._seed_if_empty()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    @contextmanager
    def _session(self) -> Iterator[sqlite3.Connection]:
        conn = self._connect()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._session() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS scans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    scan_type TEXT NOT NULL,
                    target TEXT NOT NULL,
                    subject TEXT,
                    label TEXT,
                    risk_score INTEGER NOT NULL,
                    verdict TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    predicted_malicious INTEGER NOT NULL,
                    is_benchmark INTEGER NOT NULL DEFAULT 0,
                    features_json TEXT NOT NULL,
                    attributions_json TEXT NOT NULL,
                    mitre_json TEXT NOT NULL,
                    remediations_json TEXT NOT NULL,
                    details_json TEXT NOT NULL,
                    rule_override_json TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_scans_created_at ON scans(created_at DESC);
                CREATE INDEX IF NOT EXISTS idx_scans_verdict ON scans(verdict);
                CREATE INDEX IF NOT EXISTS idx_scans_benchmark ON scans(is_benchmark);

                CREATE TABLE IF NOT EXISTS rules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    rule_type TEXT NOT NULL CHECK(rule_type IN ('allow', 'block')),
                    pattern TEXT NOT NULL,
                    match_mode TEXT NOT NULL DEFAULT 'domain' CHECK(match_mode IN ('domain', 'exact', 'contains')),
                    note TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    UNIQUE(rule_type, pattern, match_mode)
                );
                """
            )

    def _seed_if_empty(self) -> None:
        with self._session() as conn:
            rule_count = conn.execute("SELECT COUNT(*) FROM rules").fetchone()[0]
            if rule_count == 0:
                now_iso = _utc_iso(10)
                for rule in SEED_RULES:
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO rules (rule_type, pattern, match_mode, note, created_at)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (rule["rule_type"], rule["pattern"], rule["match_mode"], rule["note"], now_iso),
                    )
            scan_count = conn.execute("SELECT COUNT(*) FROM scans").fetchone()[0]
            if scan_count > 0:
                return

        # Seed benchmark scans using the live engine (without applying allow/block rule overrides
        # so benchmark metrics measure pure model accuracy fairly)
        for idx, item in enumerate(SEED_BENCHMARKS):
            ts = _utc_iso(days_ago=item.get("days_ago", 0), hour_offset=(idx % 6))
            if item["kind"] == "url":
                result = engine.analyze_url(item["url"])
                result["subject"] = item.get("note", "")
            else:
                result = engine.analyze_email(
                    sender=item["sender"],
                    subject=item["subject"],
                    body=item["body"],
                    reply_to=item.get("reply_to", ""),
                    channel=item.get("channel", "email"),
                )
            self.save_scan(
                result=result,
                label=item["label"],
                is_benchmark=True,
                created_at=ts,
            )

    # ------------------------------------------------------------------
    # Rule Matching & CRUD
    # ------------------------------------------------------------------

    def list_rules(self) -> list[dict[str, Any]]:
        with self._session() as conn:
            rows = conn.execute(
                "SELECT id, rule_type, pattern, match_mode, note, created_at "
                "FROM rules ORDER BY rule_type DESC, created_at DESC"
            ).fetchall()
        return [dict(row) for row in rows]

    def add_rule(
        self,
        rule_type: str,
        pattern: str,
        match_mode: str = "domain",
        note: str = "",
    ) -> dict[str, Any]:
        rule_type = rule_type.strip().lower()
        match_mode = match_mode.strip().lower()
        pattern = pattern.strip().lower()
        note = (note or "").strip()[:240]

        if rule_type not in ("allow", "block"):
            raise ValueError("rule_type must be 'allow' or 'block'.")
        if match_mode not in ("domain", "exact", "contains"):
            raise ValueError("match_mode must be 'domain', 'exact', or 'contains'.")
        if not pattern or len(pattern) < 3:
            raise ValueError("pattern must be at least 3 characters.")

        created_at = _utc_iso(0)
        with self._session() as conn:
            try:
                cur = conn.execute(
                    """
                    INSERT INTO rules (rule_type, pattern, match_mode, note, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (rule_type, pattern, match_mode, note, created_at),
                )
                row_id = cur.lastrowid
            except sqlite3.IntegrityError as exc:
                raise ValueError("An identical rule already exists.") from exc
            row = conn.execute("SELECT * FROM rules WHERE id = ?", (row_id,)).fetchone()
        return dict(row)

    def delete_rule(self, rule_id: int) -> bool:
        with self._session() as conn:
            cur = conn.execute("DELETE FROM rules WHERE id = ?", (rule_id,))
            return cur.rowcount > 0

    def match_rule(self, target: str, hostname: str = "") -> dict[str, Any] | None:
        """Return matching rule (blocklist takes priority over allowlist)."""
        target_l = (target or "").strip().lower()
        host_l = (hostname or "").strip().lower()
        rules = self.list_rules()
        # Sort so block rules are evaluated before allow rules
        rules.sort(key=lambda r: 0 if r["rule_type"] == "block" else 1)

        for rule in rules:
            pat = rule["pattern"].lower()
            mode = rule["match_mode"]
            if mode == "exact":
                if target_l == pat or host_l == pat:
                    return rule
            elif mode == "domain":
                if host_l and (host_l == pat or host_l.endswith("." + pat)):
                    return rule
                if not host_l and (pat in target_l):
                    return rule
            elif mode == "contains":
                if pat in target_l or (host_l and pat in host_l):
                    return rule
        return None

    # ------------------------------------------------------------------
    # Scans CRUD & Queries
    # ------------------------------------------------------------------

    def save_scan(
        self,
        result: dict[str, Any],
        label: str | None = None,
        is_benchmark: bool = False,
        created_at: str | None = None,
    ) -> dict[str, Any]:
        ts = created_at or _utc_iso(0)
        details = {
            "raw_logit": result.get("raw_logit"),
            "probability": result.get("probability"),
            "homograph": result.get("homograph"),
            "embedded_urls": result.get("embedded_urls"),
        }
        with self._session() as conn:
            cur = conn.execute(
                """
                INSERT INTO scans (
                    scan_type, target, subject, label, risk_score, verdict,
                    confidence, predicted_malicious, is_benchmark,
                    features_json, attributions_json, mitre_json,
                    remediations_json, details_json, rule_override_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    result["scan_type"],
                    result["target"],
                    result.get("subject", ""),
                    label,
                    int(result["risk_score"]),
                    result["verdict"],
                    float(result["confidence"]),
                    1 if result["predicted_malicious"] else 0,
                    1 if is_benchmark else 0,
                    json.dumps(result.get("features", {})),
                    json.dumps(result.get("attributions", [])),
                    json.dumps(result.get("mitre_tags", [])),
                    json.dumps(result.get("remediations", [])),
                    json.dumps(details),
                    json.dumps(result.get("rule_override")) if result.get("rule_override") else None,
                    ts,
                ),
            )
            scan_id = cur.lastrowid
        return self.get_scan(scan_id)  # type: ignore[return-value]

    @staticmethod
    def _deserialize_scan(row: sqlite3.Row) -> dict[str, Any]:
        details = json.loads(row["details_json"] or "{}")
        return {
            "id": row["id"],
            "scan_type": row["scan_type"],
            "target": row["target"],
            "subject": row["subject"] or "",
            "label": row["label"],
            "risk_score": row["risk_score"],
            "verdict": row["verdict"],
            "confidence": row["confidence"],
            "predicted_malicious": bool(row["predicted_malicious"]),
            "is_benchmark": bool(row["is_benchmark"]),
            "features": json.loads(row["features_json"] or "{}"),
            "attributions": json.loads(row["attributions_json"] or "[]"),
            "mitre_tags": json.loads(row["mitre_json"] or "[]"),
            "remediations": json.loads(row["remediations_json"] or "[]"),
            "raw_logit": details.get("raw_logit"),
            "probability": details.get("probability"),
            "homograph": details.get("homograph"),
            "embedded_urls": details.get("embedded_urls"),
            "rule_override": json.loads(row["rule_override_json"]) if row["rule_override_json"] else None,
            "created_at": row["created_at"],
        }

    def get_scan(self, scan_id: int) -> dict[str, Any] | None:
        with self._session() as conn:
            row = conn.execute("SELECT * FROM scans WHERE id = ?", (scan_id,)).fetchone()
        return self._deserialize_scan(row) if row else None

    def delete_scan(self, scan_id: int) -> bool:
        with self._session() as conn:
            cur = conn.execute("DELETE FROM scans WHERE id = ?", (scan_id,))
            return cur.rowcount > 0

    def list_scans(
        self,
        q: str = "",
        scan_type: str = "",
        verdict: str = "",
        benchmark_only: bool = False,
        limit: int = 100,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if q.strip():
            like = f"%{q.strip()}%"
            clauses.append("(target LIKE ? OR subject LIKE ? OR features_json LIKE ?)")
            params.extend([like, like, like])
        if scan_type.strip() and scan_type.lower() != "all":
            clauses.append("scan_type = ?")
            params.append(scan_type.strip().lower())
        if verdict.strip() and verdict.lower() != "all":
            clauses.append("verdict = ?")
            params.append(verdict.strip())
        if benchmark_only:
            clauses.append("is_benchmark = 1")

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        limit = max(1, min(int(limit), 500))
        offset = max(0, int(offset))
        sql = f"SELECT * FROM scans {where_sql} ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with self._session() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [self._deserialize_scan(r) for r in rows]

    def get_dashboard_summary(self) -> dict[str, Any]:
        scans = self.list_scans(limit=500)
        rules = self.list_rules()

        total_scans = len(scans)
        verdict_counts = {"Safe": 0, "Suspicious": 0, "Phishing": 0, "Critical": 0}
        type_counts = {"url": 0, "email": 0, "sms": 0}
        mitre_counts: dict[str, dict[str, Any]] = {}
        feature_counts: dict[str, int] = {}
        homograph_hits = 0

        for s in scans:
            v = s["verdict"]
            if v in verdict_counts:
                verdict_counts[v] += 1
            st = s["scan_type"]
            type_counts[st] = type_counts.get(st, 0) + 1
            if s["features"].get("homograph_detected") or s["features"].get("uses_punycode"):
                homograph_hits += 1
            for tag in s["mitre_tags"]:
                tid = tag["id"]
                if tid not in mitre_counts:
                    mitre_counts[tid] = {"id": tid, "name": tag["name"], "tactic": tag["tactic"], "count": 0}
                mitre_counts[tid]["count"] += 1
            for attr in s["attributions"]:
                if attr.get("direction") == "risk":
                    lbl = attr["label"]
                    feature_counts[lbl] = feature_counts.get(lbl, 0) + 1

        threats_detected = verdict_counts["Phishing"] + verdict_counts["Critical"]
        avg_risk = round(sum(s["risk_score"] for s in scans) / total_scans, 1) if total_scans else 0.0

        # Build 10-day timeline
        today = datetime.now(timezone.utc).date()
        timeline_map: dict[str, dict[str, Any]] = {}
        for i in range(9, -1, -1):
            d = (today - timedelta(days=i)).isoformat()
            timeline_map[d] = {"date": d, "label": d[5:], "safe": 0, "suspicious": 0, "malicious": 0, "total": 0}

        for s in scans:
            day_key = (s["created_at"] or "")[:10]
            if day_key in timeline_map:
                timeline_map[day_key]["total"] += 1
                if s["verdict"] == "Safe":
                    timeline_map[day_key]["safe"] += 1
                elif s["verdict"] == "Suspicious":
                    timeline_map[day_key]["suspicious"] += 1
                else:
                    timeline_map[day_key]["malicious"] += 1

        benchmark_scans = [s for s in scans if s["is_benchmark"] and s["label"] in ("phishing", "benign")]
        bench_metrics = engine.evaluate_benchmark(benchmark_scans, threshold=50)

        top_mitre = sorted(mitre_counts.values(), key=lambda x: x["count"], reverse=True)[:6]
        top_features = sorted(
            [{"label": k, "count": v} for k, v in feature_counts.items()],
            key=lambda x: x["count"],
            reverse=True,
        )[:6]

        return {
            "kpis": {
                "total_scans": total_scans,
                "threats_detected": threats_detected,
                "suspicious_count": verdict_counts["Suspicious"],
                "safe_count": verdict_counts["Safe"],
                "homograph_hits": homograph_hits,
                "avg_risk_score": avg_risk,
                "detection_f1": round(bench_metrics["f1"] * 100, 1),
                "benchmark_accuracy": round(bench_metrics["accuracy"] * 100, 1),
                "rules_count": len(rules),
                "allow_rules": sum(1 for r in rules if r["rule_type"] == "allow"),
                "block_rules": sum(1 for r in rules if r["rule_type"] == "block"),
            },
            "verdict_distribution": verdict_counts,
            "type_distribution": type_counts,
            "timeline": list(timeline_map.values()),
            "top_mitre": top_mitre,
            "top_features": top_features,
            "recent_scans": scans[:6],
        }
