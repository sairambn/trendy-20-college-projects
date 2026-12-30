"""SQLite storage for GridPulse SolarAI."""
from __future__ import annotations
import contextlib

import json
import os
import sqlite3
import time
from typing import Any

from app.engine import simulate_microgrid

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "gridpulse.db")

SEEDS = [
    {"site_name": "VIT Innovation Block Rooftop", "city": "Chennai", "monthly_kwh": 4200, "array_kw": 28, "battery_kwh": 24, "tariff_inr": 9.2, "subsidy_pct": 15},
    {"site_name": "GreenValley Residency", "city": "Bengaluru", "monthly_kwh": 850, "array_kw": 6.0, "battery_kwh": 10, "tariff_inr": 8.2, "subsidy_pct": 25},
    {"site_name": "Deccan Cold Storage Hub", "city": "Hyderabad", "monthly_kwh": 6500, "array_kw": 42, "battery_kwh": 40, "tariff_inr": 9.5, "subsidy_pct": 10},
    {"site_name": "Sahyadri Home Villa", "city": "Pune", "monthly_kwh": 620, "array_kw": 4.5, "battery_kwh": 6, "tariff_inr": 8.8, "subsidy_pct": 30},
    {"site_name": "Thar Agro Processing Unit", "city": "Jaipur", "monthly_kwh": 3100, "array_kw": 18, "battery_kwh": 16, "tariff_inr": 8.0, "subsidy_pct": 20},
]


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
            CREATE TABLE IF NOT EXISTS quotes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                site_name TEXT NOT NULL,
                city TEXT NOT NULL,
                monthly_kwh REAL NOT NULL,
                array_kw REAL NOT NULL,
                battery_kwh REAL NOT NULL,
                tariff_inr REAL NOT NULL,
                subsidy_pct REAL NOT NULL,
                net_capex_inr REAL NOT NULL,
                year1_savings_inr REAL NOT NULL,
                payback_years REAL NOT NULL,
                irr_pct REAL NOT NULL,
                co2_saved_tons_25y REAL NOT NULL,
                result_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        if conn.execute("SELECT COUNT(*) FROM quotes").fetchone()[0] == 0:
            for s in SEEDS:
                save_quote(s, db_path, conn=conn)
        conn.commit()


def save_quote(payload: dict[str, Any], db_path: str = DB_PATH, conn: sqlite3.Connection | None = None) -> dict[str, Any]:
    site_name = str(payload.get("site_name", "Untitled Microgrid")).strip()
    if not site_name:
        raise ValueError("site_name is required")
    res = simulate_microgrid(payload)
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    own = conn is None
    c = conn or connect(db_path)
    try:
        cur = c.execute(
            """INSERT INTO quotes (site_name, city, monthly_kwh, array_kw, battery_kwh, tariff_inr, subsidy_pct,
               net_capex_inr, year1_savings_inr, payback_years, irr_pct, co2_saved_tons_25y, result_json, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (site_name, res["city"], float(payload.get("monthly_kwh", 900)), res["array_kw"], res["battery_kwh"],
             float(payload.get("tariff_inr", 8.5)), float(payload.get("subsidy_pct", 20)),
             res["net_capex_inr"], res["year1_savings_inr"], res["payback_years"], res["irr_pct"],
             res["co2_saved_tons_25y"], json.dumps(res), ts),
        )
        if own:
            c.commit()
        return {"id": cur.lastrowid, "site_name": site_name, "created_at": ts, **res}
    finally:
        if own:
            c.close()


def list_quotes(db_path: str = DB_PATH) -> list[dict[str, Any]]:
    with _db_tx(db_path) as conn:
        rows = conn.execute("SELECT * FROM quotes ORDER BY id DESC").fetchall()
    return [{k: r[k] for k in r.keys() if k != "result_json"} for r in rows]


def delete_quote(qid: int, db_path: str = DB_PATH) -> bool:
    with _db_tx(db_path) as conn:
        cur = conn.execute("DELETE FROM quotes WHERE id = ?", (qid,))
        conn.commit()
        return cur.rowcount > 0
