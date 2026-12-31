"""SQLite persistence for DisasterAlert Net alerts & evacuation logs."""
from __future__ import annotations
import contextlib, os, sqlite3, time
from app.engine import dijkstra_safe_route, hazard_risk_score

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "disaster.db")
SEEDS = [
    ("Coastal Ward A Flood Watch", "Z1", "Z10", "flood", 165, 86, 68, 2.4),
    ("Bay Cyclone Evacuation", "Z1", "Z10", "cyclone", 130, 62, 138, 2.1),
    ("Old Bridge Seismic Drill", "Z5", "Z10", "quake", 20, 35, 30, 5.8),
    ("Central Monsoon Advisory", "Z2", "Z9", "flood", 95, 72, 48, 1.8),
    ("Normal Clear Conditions", "Z3", "Z10", "flood", 10, 18, 18, 1.2),
]

def connect(db_path=DB_PATH):
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    c = sqlite3.connect(db_path); c.row_factory = sqlite3.Row; return c

@contextlib.contextmanager
def _db_tx(db_path):
    c = connect(db_path)
    try: yield c; c.commit()
    except Exception: c.rollback(); raise
    finally: c.close()

def init_db(db_path=DB_PATH):
    with _db_tx(db_path) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, start_zone TEXT, goal_zone TEXT,
            avoid_hazard TEXT, composite_risk REAL, level TEXT, route_path TEXT, risk_cost REAL, created_at TEXT)""")
        if c.execute("SELECT COUNT(*) FROM alerts").fetchone()[0] == 0:
            for t, s, g, hz, rn, rv, wd, sq in SEEDS:
                save_alert(t, s, g, hz, rn, rv, wd, sq, db_path, conn=c)

def save_alert(title, start, goal, avoid, rain, river, wind, seis, db_path=DB_PATH, conn=None):
    rk = hazard_risk_score(float(rain), float(river), float(wind), float(seis))
    rt = dijkstra_safe_route(start, goal, avoid)
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    own = conn is None; c = conn or connect(db_path)
    try:
        cur = c.execute("INSERT INTO alerts (title,start_zone,goal_zone,avoid_hazard,composite_risk,level,route_path,risk_cost,created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                        (title or "Evacuation Alert", start, goal, avoid, rk["composite_risk"], rk["level"], " -> ".join(rt["path"]), rt["risk_cost"], ts))
        if own: c.commit()
        return {"id": cur.lastrowid, "title": title, "risk": rk, "route": rt, "created_at": ts}
    finally:
        if own: c.close()

def list_alerts(db_path=DB_PATH):
    with _db_tx(db_path) as c:
        return [dict(r) for r in c.execute("SELECT * FROM alerts ORDER BY id DESC").fetchall()]

def delete_alert(aid: int, db_path=DB_PATH):
    with _db_tx(db_path) as c:
        return c.execute("DELETE FROM alerts WHERE id = ?", (aid,)).rowcount > 0
