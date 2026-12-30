"""SQLite storage for CarbonTrack ESG."""
from __future__ import annotations
import contextlib

import os, sqlite3, time
from typing import Any
from app.engine import calc_entry_tco2e

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "carbontrack.db")

SEEDS = [
    ("HQ Campus", "2026-Q2", "electricity_kwh", 42000),
    ("HQ Campus", "2026-Q2", "diesel_liters", 1850),
    ("HQ Campus", "2026-Q2", "refrigerant_kg", 3.5),
    ("Tech Park B", "2026-Q2", "electricity_kwh", 28500),
    ("Tech Park B", "2026-Q2", "cloud_compute_kwh", 14200),
    ("Sales Ops", "2026-Q2", "flight_short_km", 24000),
    ("Sales Ops", "2026-Q2", "flight_long_km", 38000),
    ("HQ Campus", "2026-Q2", "commute_car_km", 46000),
    ("Warehouse West", "2026-Q2", "freight_ton_km", 31000),
    ("HQ Campus", "2026-Q2", "waste_landfill_kg", 4200),
]

def connect(db_path: str = DB_PATH) -> sqlite3.Connection:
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

def init_db(db_path: str = DB_PATH) -> None:
    with _db_tx(db_path) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS emissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            facility TEXT NOT NULL, period TEXT NOT NULL, activity_key TEXT NOT NULL,
            label TEXT NOT NULL, scope INTEGER NOT NULL, unit TEXT NOT NULL,
            quantity REAL NOT NULL, kg_per_unit REAL NOT NULL, tco2e REAL NOT NULL, created_at TEXT NOT NULL)""")
        if c.execute("SELECT COUNT(*) FROM emissions").fetchone()[0] == 0:
            for fac, per, key, qty in SEEDS:
                add_entry({"facility": fac, "period": per, "activity_key": key, "quantity": qty}, db_path, conn=c)
        c.commit()

def add_entry(payload: dict[str, Any], db_path: str = DB_PATH, conn: sqlite3.Connection | None = None) -> dict[str, Any]:
    res = calc_entry_tco2e(str(payload.get("activity_key", "")), float(payload.get("quantity", 0)))
    fac = str(payload.get("facility", "HQ Campus")).strip() or "HQ Campus"
    per = str(payload.get("period", "2026-Q2")).strip() or "2026-Q2"
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    own = conn is None
    c = conn or connect(db_path)
    try:
        cur = c.execute("INSERT INTO emissions (facility,period,activity_key,label,scope,unit,quantity,kg_per_unit,tco2e,created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                        (fac, per, res["activity_key"], res["label"], res["scope"], res["unit"], res["quantity"], res["kg_per_unit"], res["tco2e"], ts))
        if own: c.commit()
        return {"id": cur.lastrowid, "facility": fac, "period": per, "created_at": ts, **res}
    finally:
        if own: c.close()

def list_entries(db_path: str = DB_PATH) -> list[dict[str, Any]]:
    with _db_tx(db_path) as c:
        return [dict(r) for r in c.execute("SELECT * FROM emissions ORDER BY scope ASC, tco2e DESC").fetchall()]

def delete_entry(eid: int, db_path: str = DB_PATH) -> bool:
    with _db_tx(db_path) as c:
        cur = c.execute("DELETE FROM emissions WHERE id = ?", (eid,))
        c.commit()
        return cur.rowcount > 0
