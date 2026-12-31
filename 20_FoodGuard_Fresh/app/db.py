"""SQLite persistence for FoodGuard Fresh cold-chain batches."""
from __future__ import annotations
import contextlib, os, sqlite3, time
from app.engine import predict_shelf_life

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "foodguard.db")
SEEDS = [
    ("Dairy Crate #D-104", "Fresh Milk", 4.5, 24, 72),
    ("Poultry Reefer #P-21", "Chicken Fillet", 9.5, 30, 82),
    ("Organic Greens #G-08", "Leafy Greens", 6.0, 48, 86),
    ("Berry Air Freight #B-15", "Strawberries", 11.0, 40, 88),
    ("Paneer Cold Room #N-03", "Paneer Block", 4.0, 18, 70),
    ("Milk Excursion #D-109", "Fresh Milk", 16.0, 36, 80),
]

def connect(db_path=DB_PATH):
    os.makedirs(os.path.dirname(db_path), exist_ok=True); c=sqlite3.connect(db_path); c.row_factory=sqlite3.Row; return c
@contextlib.contextmanager
def _db_tx(db_path):
    c=connect(db_path)
    try: yield c; c.commit()
    except Exception: c.rollback(); raise
    finally: c.close()
def init_db(db_path=DB_PATH):
    with _db_tx(db_path) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS batches (id INTEGER PRIMARY KEY AUTOINCREMENT, batch_name TEXT, item TEXT, temp_c REAL, hours_elapsed REAL, humidity_pct REAL, freshness_pct REAL, remaining_hours REAL, status TEXT, accel REAL, created_at TEXT)""")
        if c.execute("SELECT COUNT(*) FROM batches").fetchone()[0]==0:
            for bn, it, t, h, hum in SEEDS: save_batch(bn, it, t, h, hum, db_path, conn=c)
def save_batch(batch_name, item, temp_c, hours, humidity, db_path=DB_PATH, conn=None):
    pr=predict_shelf_life(item, float(temp_c), float(hours), float(humidity))
    ts=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())
    own=conn is None; c=conn or connect(db_path)
    try:
        cur=c.execute("INSERT INTO batches (batch_name,item,temp_c,hours_elapsed,humidity_pct,freshness_pct,remaining_hours,status,accel,created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                      (batch_name or f"{item} Batch", item, float(temp_c), float(hours), float(humidity), pr["freshness_pct"], pr["remaining_hours"], pr["status"], pr["acceleration_factor"], ts))
        if own: c.commit()
        return {"id":cur.lastrowid,"batch_name":batch_name,"created_at":ts,**pr}
    finally:
        if own: c.close()
def list_batches(db_path=DB_PATH):
    with _db_tx(db_path) as c: return [dict(r) for r in c.execute("SELECT * FROM batches ORDER BY freshness_pct ASC, id DESC").fetchall()]
def delete_batch(bid: int, db_path=DB_PATH):
    with _db_tx(db_path) as c: return c.execute("DELETE FROM batches WHERE id = ?", (bid,)).rowcount > 0
