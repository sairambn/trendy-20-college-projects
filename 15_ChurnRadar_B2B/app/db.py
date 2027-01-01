"""SQLite storage for ChurnRadar B2B."""
from __future__ import annotations
import contextlib
import os, sqlite3
from app.engine import saas_summary
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "churnradar.db")
SEEDS = [
    ("Apex FinTech", 85000, 62, 7, 2, 24, 1),
    ("CloudMesh Labs", 120000, 40, 4, 4, 14, 0),
    ("Nova Retail", 45000, 8, 1, 9, 1, 0),
    ("Orbit Logistics", 65000, 52, 5, 3, 18, 1),
    ("Zenith Health", 95000, 5, 0, 10, 1, 0),
    ("Pulse Media", 55000, 28, 3, 6, 9, 0),
]
COHORTS = [
    {"cohort": "2026-Q1", "m": [100, 94, 89, 85, 82, 80]},
    {"cohort": "2026-Q2", "m": [100, 96, 91, 88, 86]},
    {"cohort": "2026-Q3", "m": [100, 95, 92, 90]},
    {"cohort": "2026-Q4", "m": [100, 97, 94]},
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
        c.execute("CREATE TABLE IF NOT EXISTS accounts (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, mrr_inr REAL, usage_drop_pct REAL, support_tickets_30d INT, nps INT, days_since_login INT, failed_payments INT)")
        if c.execute("SELECT COUNT(*) FROM accounts").fetchone()[0]==0:
            c.executemany("INSERT INTO accounts (name,mrr_inr,usage_drop_pct,support_tickets_30d,nps,days_since_login,failed_payments) VALUES (?,?,?,?,?,?,?)", SEEDS)
        c.commit()
def dashboard(db_path=DB_PATH):
    with _db_tx(db_path) as c: rows=[dict(r) for r in c.execute("SELECT * FROM accounts").fetchall()]
    return {**saas_summary(rows), "cohorts": COHORTS}
def add_account(p, db_path=DB_PATH):
    with _db_tx(db_path) as c:
        c.execute("INSERT INTO accounts (name,mrr_inr,usage_drop_pct,support_tickets_30d,nps,days_since_login,failed_payments) VALUES (?,?,?,?,?,?,?)",
                  (p["name"],float(p["mrr_inr"]),float(p.get("usage_drop_pct",10)),int(p.get("support_tickets_30d",1)),int(p.get("nps",7)),int(p.get("days_since_login",3)),int(p.get("failed_payments",0))))
        c.commit()
    return dashboard(db_path)
def delete_account(aid: int, db_path=DB_PATH) -> bool:
    with _db_tx(db_path) as c:
        cur=c.execute("DELETE FROM accounts WHERE id = ?", (aid,))
        c.commit()
        return cur.rowcount > 0
