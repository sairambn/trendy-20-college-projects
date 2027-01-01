"""SQLite storage for StockIQ Forecast."""
from __future__ import annotations
import contextlib
import os, sqlite3
from app.engine import classify_abc_xyz
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "stockiq.db")
SEEDS = [
    ("SKU-101", "Lithium Battery Pack", 4200, 1200, 180, 10, 950, 95, 0.14),
    ("SKU-102", "Solar Micro-Inverter", 1800, 1500, 260, 14, 2400, 180, 0.25),
    ("SKU-103", "Smart IoT Sensor Node", 6400, 600, 65, 7, 380, 210, 0.32),
    ("SKU-104", "USB-C Fast Cable", 14000, 300, 18, 5, 95, 620, 0.12),
    ("SKU-105", "Thermal Label Roll", 9000, 250, 12, 4, 48, 880, 0.45),
    ("SKU-106", "Edge AI Dev Board", 950, 1800, 320, 18, 4200, 28, 0.42),
]
def connect(db_path=DB_PATH):
    os.makedirs(os.path.dirname(db_path), exist_ok=True); c=sqlite3.connect(db_path); c.row_factory=sqlite3.Row; return c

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
        c.execute("CREATE TABLE IF NOT EXISTS skus (code TEXT PRIMARY KEY, name TEXT, annual_demand REAL, order_cost_inr REAL, holding_cost_inr REAL, lead_days REAL, unit_cost_inr REAL, on_hand REAL, demand_cv REAL)")
        if c.execute("SELECT COUNT(*) FROM skus").fetchone()[0]==0:
            c.executemany("INSERT INTO skus VALUES (?,?,?,?,?,?,?,?,?)", SEEDS)
        c.commit()
def list_analyzed(db_path=DB_PATH):
    with _db_tx(db_path) as c:
        return classify_abc_xyz([dict(r) for r in c.execute("SELECT * FROM skus").fetchall()])
def add_sku(p, db_path=DB_PATH):
    with _db_tx(db_path) as c:
        c.execute("INSERT OR REPLACE INTO skus VALUES (?,?,?,?,?,?,?,?,?)", (p["code"],p["name"],float(p["annual_demand"]),float(p.get("order_cost_inr",500)),float(p.get("holding_cost_inr",40)),float(p.get("lead_days",7)),float(p["unit_cost_inr"]),float(p.get("on_hand",0)),float(p.get("demand_cv",0.2))))
        c.commit()
    return list_analyzed(db_path)
def delete_sku(code: str, db_path=DB_PATH) -> bool:
    with _db_tx(db_path) as c:
        cur=c.execute("DELETE FROM skus WHERE code = ?", (code,))
        c.commit()
        return cur.rowcount > 0
