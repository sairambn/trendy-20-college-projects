"""SQLite storage for RouteOpt SmartCity."""
from __future__ import annotations
import contextlib
import os, sqlite3
from typing import Any

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "routeopt.db")

SEEDS = [
    ("Central Depot", 50, 50, 0, "depot"),
    ("Anna Nagar Hub", 14, 18, 120, "bin"),
    ("Velachery Sector 4", 82, 78, 95, "bin"),
    ("T. Nagar Market", 24, 72, 160, "bin"),
    ("Adyar Tech Zone", 76, 20, 110, "bin"),
    ("Guindy Industrial", 60, 86, 180, "bin"),
    ("Egmore Station", 28, 30, 140, "bin"),
    ("Sholinganallur", 88, 48, 85, "bin"),
    ("Mylapore Plaza", 42, 14, 105, "bin"),
    ("Tambaram Gate", 12, 84, 130, "bin"),
    ("Porur Junction", 18, 52, 90, "bin"),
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
        c.execute("""CREATE TABLE IF NOT EXISTS stops (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, x REAL NOT NULL, y REAL NOT NULL, demand_kg REAL DEFAULT 100, stop_type TEXT DEFAULT 'bin')""")
        if c.execute("SELECT COUNT(*) FROM stops").fetchone()[0] == 0:
            c.executemany("INSERT INTO stops (name,x,y,demand_kg,stop_type) VALUES (?,?,?,?,?)", SEEDS)
        c.commit()

def list_stops(db_path=DB_PATH) -> list[dict[str, Any]]:
    with _db_tx(db_path) as c:
        return [dict(r) for r in c.execute("SELECT * FROM stops ORDER BY CASE WHEN stop_type='depot' THEN 0 ELSE 1 END, id ASC").fetchall()]

def add_stop(p: dict[str, Any], db_path=DB_PATH) -> dict[str, Any]:
    name = str(p.get("name", "")).strip()
    if not name: raise ValueError("name is required")
    x = max(4.0, min(96.0, float(p.get("x", 50))))
    y = max(4.0, min(96.0, float(p.get("y", 50))))
    d = max(0.0, float(p.get("demand_kg", 80)))
    with _db_tx(db_path) as c:
        cur = c.execute("INSERT INTO stops (name,x,y,demand_kg,stop_type) VALUES (?,?,?,?,'bin')", (name, x, y, d))
        c.commit()
        return {"id": cur.lastrowid, "name": name, "x": x, "y": y, "demand_kg": d, "stop_type": "bin"}

def delete_stop(sid: int, db_path=DB_PATH) -> bool:
    with _db_tx(db_path) as c:
        cur = c.execute("DELETE FROM stops WHERE id = ? AND stop_type != 'depot'", (sid,))
        c.commit()
        return cur.rowcount > 0
