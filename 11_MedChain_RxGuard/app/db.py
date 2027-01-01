"""SQLite storage for MedChain RxGuard."""
from __future__ import annotations
import contextlib
import json, os, sqlite3, time
from app.engine import check_prescription
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "medchain.db")
SEEDS = [
    ("Ramesh Kumar", 68, 55, ["warfarin","aspirin","clarithromycin"], ["penicillin"]),
    ("Priya Nair", 42, 92, ["clopidogrel","omeprazole","atorvastatin"], []),
    ("Arjun Patel", 58, 26, ["metformin","lisinopril","ibuprofen"], []),
    ("Sneha Rao", 34, 98, ["paracetamol","azithromycin","pantoprazole"], []),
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
        c.execute("""CREATE TABLE IF NOT EXISTS prescriptions (id INTEGER PRIMARY KEY AUTOINCREMENT, patient TEXT, age INT, egfr REAL, drugs_json TEXT, allergies_json TEXT, safety_score INT, status TEXT, alert_count INT, created_at TEXT)""")
        if c.execute("SELECT COUNT(*) FROM prescriptions").fetchone()[0]==0:
            for p,a,e,dr,al in SEEDS: save_rx(p,a,e,dr,al,db_path,conn=c)
        c.commit()
def save_rx(patient, age, egfr, drugs, allergies, db_path=DB_PATH, conn=None):
    res=check_prescription(drugs, allergies, age, egfr)
    ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    own=conn is None; c=conn or connect(db_path)
    try:
        cur=c.execute("INSERT INTO prescriptions (patient,age,egfr,drugs_json,allergies_json,safety_score,status,alert_count,created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                      (patient,age,egfr,json.dumps(drugs),json.dumps(allergies),res["safety_score"],res["status"],res["alert_count"],ts))
        if own: c.commit()
        return {"id":cur.lastrowid,"patient":patient,**res}
    finally:
        if own: c.close()
def list_rx(db_path=DB_PATH):
    with _db_tx(db_path) as c:
        return [{**dict(r),"drugs":json.loads(r["drugs_json"]),"allergies":json.loads(r["allergies_json"])} for r in c.execute("SELECT * FROM prescriptions ORDER BY id DESC").fetchall()]
def delete_rx(rid: int, db_path=DB_PATH) -> bool:
    with _db_tx(db_path) as c:
        cur=c.execute("DELETE FROM prescriptions WHERE id = ?", (rid,))
        c.commit()
        return cur.rowcount > 0
