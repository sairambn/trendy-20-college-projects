"""SQLite persistence for HireFair ATS fairness & JD audits."""
from __future__ import annotations
import contextlib, os, sqlite3, time
from app.engine import audit_jd, disparate_impact_audit

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "hirefair.db")
SEEDS = [
    ("Q4 Backend Engineer Drive", [{"group":"Group A","applicants":100,"selected":40},{"group":"Group B","applicants":100,"selected":35},{"group":"Group C","applicants":80,"selected":29}], "Seeking an experienced Python engineer with strong collaboration skills."),
    ("Sales Lead Cohort (Flagged)", [{"group":"Group A","applicants":100,"selected":52},{"group":"Group B","applicants":100,"selected":22}], "Looking for a fearless rockstar ninja with aggressive drive and manpower focus."),
    ("Campus AI&DS Interns", [{"group":"Group A","applicants":120,"selected":36},{"group":"Group B","applicants":90,"selected":25}], "We welcome analytical students passionate about responsible machine learning."),
    ("Cloud Architect Search", [{"group":"Group A","applicants":60,"selected":18},{"group":"Group B","applicants":50,"selected":14}], "Seeking a cloud specialist fluent in Kubernetes and distributed systems."),
    ("Support Desk Audit (Skewed)", [{"group":"Group A","applicants":80,"selected":44},{"group":"Group B","applicants":80,"selected":19}], "Hiring young and energetic digital native who is a native speaker."),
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
        c.execute("""CREATE TABLE IF NOT EXISTS audits (id INTEGER PRIMARY KEY AUTOINCREMENT, drive_name TEXT, inclusivity_score INT, flag_count INT, di_ratio REAL, verdict TEXT, created_at TEXT)""")
        if c.execute("SELECT COUNT(*) FROM audits").fetchone()[0]==0:
            for nm, gr, jd in SEEDS: save_audit(nm, gr, jd, db_path, conn=c)
def save_audit(drive_name, groups, jd_text, db_path=DB_PATH, conn=None):
    jr=audit_jd(jd_text); fr=disparate_impact_audit(groups); ts=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())
    own=conn is None; c=conn or connect(db_path)
    try:
        cur=c.execute("INSERT INTO audits (drive_name,inclusivity_score,flag_count,di_ratio,verdict,created_at) VALUES (?,?,?,?,?,?)",
                      (drive_name or "Hiring Drive", jr["inclusivity_score"], jr["flag_count"], fr["disparate_impact_ratio"], fr["verdict"], ts))
        if own: c.commit()
        return {"id":cur.lastrowid,"drive_name":drive_name,"jd":jr,"fairness":fr,"created_at":ts}
    finally:
        if own: c.close()
def list_audits(db_path=DB_PATH):
    with _db_tx(db_path) as c: return [dict(r) for r in c.execute("SELECT * FROM audits ORDER BY id DESC").fetchall()]
def delete_audit(aid: int, db_path=DB_PATH):
    with _db_tx(db_path) as c: return c.execute("DELETE FROM audits WHERE id = ?", (aid,)).rowcount > 0
