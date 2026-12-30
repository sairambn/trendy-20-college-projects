"""SQLite ledger storage for ChainCert Verify."""
from __future__ import annotations
import contextlib

import os
import sqlite3
import time
from typing import Any

from app.engine import (
    DEFAULT_DIFFICULTY,
    compute_certificate_hash,
    mine_block,
    verify_chain,
)

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "chaincert.db")

SEED_CERT_BATCHES = [
    [
        {"cert_id": "CERT-2026-1001", "student_name": "Aarav Krishnamurthy", "roll_number": "22CSE104", "degree": "B.Tech", "department": "Computer Science", "institution": "National Institute of Technology", "cgpa": 9.18, "issue_date": "2026-06-15"},
        {"cert_id": "CERT-2026-1002", "student_name": "Meera Sundaram", "roll_number": "22AI027", "degree": "B.Tech", "department": "AI & Data Science", "institution": "National Institute of Technology", "cgpa": 9.42, "issue_date": "2026-06-15"},
    ],
    [
        {"cert_id": "CERT-2026-1003", "student_name": "Rohan Deshmukh", "roll_number": "22IT051", "degree": "B.Tech", "department": "Information Technology", "institution": "National Institute of Technology", "cgpa": 8.64, "issue_date": "2026-06-18"},
        {"cert_id": "CERT-2026-1004", "student_name": "Ananya Iyer", "roll_number": "22CS089", "degree": "B.Tech", "department": "Cyber Security", "institution": "National Institute of Technology", "cgpa": 9.05, "issue_date": "2026-06-18"},
    ],
    [
        {"cert_id": "CERT-2026-1005", "student_name": "Vikramaditya Nair", "roll_number": "24MCA012", "degree": "MCA", "department": "Computer Applications", "institution": "Anna University Campus", "cgpa": 8.87, "issue_date": "2026-06-22"},
        {"cert_id": "CERT-2026-1006", "student_name": "Priya Venkatesh", "roll_number": "22ECE041", "degree": "B.E", "department": "Electronics & Comm.", "institution": "Anna University Campus", "cgpa": 8.95, "issue_date": "2026-06-22"},
    ],
]


def _utc_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def connect(db_path: str = DB_PATH) -> sqlite3.Connection:
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn



@contextlib.contextmanager
def _db_tx(db_path):
    c = connect(db_path)
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()

def init_db(db_path: str = DB_PATH) -> None:
    with _db_tx(db_path) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS blocks (
                block_index INTEGER PRIMARY KEY,
                timestamp TEXT NOT NULL,
                prev_hash TEXT NOT NULL,
                merkle_root TEXT NOT NULL,
                nonce INTEGER NOT NULL,
                difficulty INTEGER NOT NULL,
                block_hash TEXT NOT NULL,
                mine_ms REAL DEFAULT 0
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS certificates (
                cert_id TEXT PRIMARY KEY,
                block_index INTEGER NOT NULL,
                student_name TEXT NOT NULL,
                roll_number TEXT NOT NULL,
                degree TEXT NOT NULL,
                department TEXT NOT NULL,
                institution TEXT NOT NULL,
                cgpa REAL NOT NULL,
                issue_date TEXT NOT NULL,
                cert_hash TEXT NOT NULL,
                revoked INTEGER DEFAULT 0,
                FOREIGN KEY (block_index) REFERENCES blocks(block_index)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS verify_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cert_id TEXT NOT NULL,
                result TEXT NOT NULL,
                checked_at TEXT NOT NULL
            )
        """)
        count = conn.execute("SELECT COUNT(*) FROM blocks").fetchone()[0]
        if count == 0:
            prev_hash = "0" * 64
            genesis = mine_block(0, prev_hash, [], difficulty=DEFAULT_DIFFICULTY, timestamp="2026-06-01T00:00:00Z")
            conn.execute(
                "INSERT INTO blocks (block_index, timestamp, prev_hash, merkle_root, nonce, difficulty, block_hash, mine_ms) VALUES (?,?,?,?,?,?,?,?)",
                (genesis["block_index"], genesis["timestamp"], genesis["prev_hash"], genesis["merkle_root"], genesis["nonce"], genesis["difficulty"], genesis["block_hash"], genesis["mine_ms"]),
            )
            prev_hash = genesis["block_hash"]
            for idx, batch in enumerate(SEED_CERT_BATCHES, start=1):
                hashed = [{**c, "cert_hash": compute_certificate_hash(c)} for c in batch]
                blk = mine_block(idx, prev_hash, hashed, difficulty=DEFAULT_DIFFICULTY, timestamp=f"2026-06-{15 + idx*3:02d}T10:00:00Z")
                conn.execute(
                    "INSERT INTO blocks (block_index, timestamp, prev_hash, merkle_root, nonce, difficulty, block_hash, mine_ms) VALUES (?,?,?,?,?,?,?,?)",
                    (blk["block_index"], blk["timestamp"], blk["prev_hash"], blk["merkle_root"], blk["nonce"], blk["difficulty"], blk["block_hash"], blk["mine_ms"]),
                )
                for c in hashed:
                    conn.execute(
                        "INSERT INTO certificates (cert_id, block_index, student_name, roll_number, degree, department, institution, cgpa, issue_date, cert_hash, revoked) VALUES (?,?,?,?,?,?,?,?,?,?,0)",
                        (c["cert_id"], idx, c["student_name"], c["roll_number"], c["degree"], c["department"], c["institution"], c["cgpa"], c["issue_date"], c["cert_hash"]),
                    )
                prev_hash = blk["block_hash"]
        conn.commit()


def get_chain_data(db_path: str = DB_PATH) -> tuple[list[dict[str, Any]], dict[int, list[dict[str, Any]]]]:
    with _db_tx(db_path) as conn:
        blocks = [dict(r) for r in conn.execute("SELECT * FROM blocks ORDER BY block_index ASC").fetchall()]
        certs = [dict(r) for r in conn.execute("SELECT * FROM certificates ORDER BY block_index ASC, cert_id ASC").fetchall()]
    by_block: dict[int, list[dict[str, Any]]] = {int(b["block_index"]): [] for b in blocks}
    for c in certs:
        by_block.setdefault(int(c["block_index"]), []).append(c)
    return blocks, by_block


def list_certificates(db_path: str = DB_PATH) -> list[dict[str, Any]]:
    with _db_tx(db_path) as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM certificates ORDER BY block_index DESC, cert_id DESC").fetchall()]


def issue_certificate(payload: dict[str, Any], db_path: str = DB_PATH) -> dict[str, Any]:
    cert_id = str(payload.get("cert_id") or f"CERT-2026-{int(time.time()) % 9000 + 1000}").strip()
    cert = {
        "cert_id": cert_id,
        "student_name": str(payload.get("student_name", "")).strip(),
        "roll_number": str(payload.get("roll_number", "")).strip(),
        "degree": str(payload.get("degree", "B.Tech")).strip(),
        "department": str(payload.get("department", "Computer Science")).strip(),
        "institution": str(payload.get("institution", "National Institute of Technology")).strip(),
        "cgpa": round(float(payload.get("cgpa", 0.0)), 2),
        "issue_date": str(payload.get("issue_date") or time.strftime("%Y-%m-%d")).strip(),
    }
    if not cert["student_name"] or not cert["roll_number"]:
        raise ValueError("student_name and roll_number are required")
    cert["cert_hash"] = compute_certificate_hash(cert)
    difficulty = int(payload.get("difficulty", DEFAULT_DIFFICULTY))
    with _db_tx(db_path) as conn:
        latest = conn.execute("SELECT block_index, block_hash FROM blocks ORDER BY block_index DESC LIMIT 1").fetchone()
        new_idx = int(latest["block_index"]) + 1 if latest else 0
        prev_hash = str(latest["block_hash"]) if latest else "0" * 64
        blk = mine_block(new_idx, prev_hash, [cert], difficulty=difficulty)
        conn.execute(
            "INSERT INTO blocks (block_index, timestamp, prev_hash, merkle_root, nonce, difficulty, block_hash, mine_ms) VALUES (?,?,?,?,?,?,?,?)",
            (blk["block_index"], blk["timestamp"], blk["prev_hash"], blk["merkle_root"], blk["nonce"], blk["difficulty"], blk["block_hash"], blk["mine_ms"]),
        )
        conn.execute(
            "INSERT INTO certificates (cert_id, block_index, student_name, roll_number, degree, department, institution, cgpa, issue_date, cert_hash, revoked) VALUES (?,?,?,?,?,?,?,?,?,?,0)",
            (cert["cert_id"], new_idx, cert["student_name"], cert["roll_number"], cert["degree"], cert["department"], cert["institution"], cert["cgpa"], cert["issue_date"], cert["cert_hash"]),
        )
        conn.commit()
    return {"certificate": cert, "block": blk}


def verify_certificate_id(cert_id: str, db_path: str = DB_PATH) -> dict[str, Any]:
    blocks, by_block = get_chain_data(db_path)
    audit = verify_chain(blocks, by_block)
    with _db_tx(db_path) as conn:
        row = conn.execute("SELECT * FROM certificates WHERE cert_id = ?", (cert_id.strip(),)).fetchone()
        if not row:
            conn.execute("INSERT INTO verify_logs (cert_id, result, checked_at) VALUES (?, 'NOT_FOUND', ?)", (cert_id.strip(), _utc_now()))
            conn.commit()
            return {"found": False, "valid": False, "status": "NOT_FOUND", "cert_id": cert_id.strip(), "chain_valid": audit["chain_valid"]}
        cert = dict(row)
        recomputed = compute_certificate_hash(cert)
        hash_ok = recomputed == cert["cert_hash"]
        block_status = next((s for s in audit["block_statuses"] if s["block_index"] == cert["block_index"]), {"valid": False, "issues": ["Block missing"]})
        if cert["revoked"]:
            status, valid = "REVOKED", False
        elif not hash_ok or not block_status["valid"]:
            status, valid = "TAMPERED", False
        else:
            status, valid = "VERIFIED", True
        conn.execute("INSERT INTO verify_logs (cert_id, result, checked_at) VALUES (?, ?, ?)", (cert["cert_id"], status, _utc_now()))
        conn.commit()
        return {"found": True, "valid": valid, "status": status, "certificate": cert, "recomputed_hash": recomputed, "hash_match": hash_ok, "block_valid": block_status["valid"], "issues": block_status["issues"], "chain_valid": audit["chain_valid"]}


def tamper_certificate(cert_id: str, new_cgpa: float, db_path: str = DB_PATH) -> dict[str, Any]:
    """Deliberately alters a stored DB column WITHOUT updating hashes to demonstrate tamper detection."""
    with _db_tx(db_path) as conn:
        cur = conn.execute("UPDATE certificates SET cgpa = ? WHERE cert_id = ?", (round(float(new_cgpa), 2), cert_id.strip()))
        conn.commit()
        if cur.rowcount == 0:
            raise KeyError("Certificate not found")
    return verify_certificate_id(cert_id, db_path)


def repair_certificate_hash(cert_id: str, db_path: str = DB_PATH) -> dict[str, Any]:
    """Restores original state by re-anchoring demo DB (re-mints clean seed CGPA or re-mines chain)."""
    with _db_tx(db_path) as conn:
        row = conn.execute("SELECT * FROM certificates WHERE cert_id = ?", (cert_id.strip(),)).fetchone()
        if not row:
            raise KeyError("Certificate not found")
        cert = dict(row)
        orig_map = {c["cert_id"]: c["cgpa"] for batch in SEED_CERT_BATCHES for c in batch}
        if cert_id in orig_map:
            conn.execute("UPDATE certificates SET cgpa = ? WHERE cert_id = ?", (orig_map[cert_id], cert_id))
            conn.commit()
    return verify_certificate_id(cert_id, db_path)


def revoke_certificate(cert_id: str, revoked: bool = True, db_path: str = DB_PATH) -> dict[str, Any]:
    with _db_tx(db_path) as conn:
        cur = conn.execute("UPDATE certificates SET revoked = ? WHERE cert_id = ?", (1 if revoked else 0, cert_id.strip()))
        conn.commit()
        if cur.rowcount == 0:
            raise KeyError("Certificate not found")
    return verify_certificate_id(cert_id, db_path)


def get_logs(db_path: str = DB_PATH) -> list[dict[str, Any]]:
    with _db_tx(db_path) as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM verify_logs ORDER BY id DESC LIMIT 40").fetchall()]
