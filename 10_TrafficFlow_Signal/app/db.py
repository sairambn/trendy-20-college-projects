"""SQLite storage for TrafficFlow Signal."""
from __future__ import annotations
import contextlib
import json, os, sqlite3, time
from typing import Any
from app.engine import compute_webster_timing

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "traffic.db")

SEEDS = [
    ("Morning Rush (IT Corridor)", {"N": 820, "S": 460, "E": 310, "W": 290}),
    ("Evening Outbound Peak", {"N": 410, "S": 860, "E": 520, "W": 340}),
    ("Cross-Town Market Surge", {"N": 300, "S": 320, "E": 790, "W": 690}),
    ("Off-Peak Midday", {"N": 260, "S": 240, "E": 220, "W": 210}),
]

def connect(db_path=DB_PATH):
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    c = sqlite3.connect(db_path); c.row_factory = sqlite3.Row; return c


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

def init_db(db_path=DB_PATH):
    with _db_tx(db_path) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT, scenario TEXT NOT NULL, flows_json TEXT NOT NULL,
            emergency_lane TEXT, cycle_s REAL, avg_adaptive_delay_s REAL, delay_reduction_pct REAL, created_at TEXT)""")
        if c.execute("SELECT COUNT(*) FROM snapshots").fetchone()[0] == 0:
            for name, fl in SEEDS:
                save_snapshot(name, fl, None, db_path, conn=c)
        c.commit()

def save_snapshot(name: str, flows: dict[str, Any], emergency: str | None, db_path=DB_PATH, conn=None):
    res = compute_webster_timing(flows, emergency_lane=emergency)
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    own = conn is None; c = conn or connect(db_path)
    try:
        cur = c.execute("INSERT INTO snapshots (scenario,flows_json,emergency_lane,cycle_s,avg_adaptive_delay_s,delay_reduction_pct,created_at) VALUES (?,?,?,?,?,?,?)",
                        (name, json.dumps(flows), emergency or "NONE", res["cycle_s"], res["avg_adaptive_delay_s"], res["delay_reduction_pct"], ts))
        if own: c.commit()
        return {"id": cur.lastrowid, "scenario": name, **res}
    finally:
        if own: c.close()

def list_snapshots(db_path=DB_PATH):
    with _db_tx(db_path) as c:
        return [dict(r) for r in c.execute("SELECT * FROM snapshots ORDER BY id DESC LIMIT 20").fetchall()]

def delete_snapshot(sid: int, db_path=DB_PATH) -> bool:
    with _db_tx(db_path) as c:
        cur = c.execute("DELETE FROM snapshots WHERE id = ?", (sid,))
        c.commit()
        return cur.rowcount > 0
