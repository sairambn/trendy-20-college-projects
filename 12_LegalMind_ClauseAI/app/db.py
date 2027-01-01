"""SQLite storage for LegalMind ClauseAI."""
from __future__ import annotations
import contextlib
import json, os, sqlite3, time
from app.engine import analyze_contract
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "legalmind.db")
SEEDS = [
    ("SaaS Vendor MSA (High Risk)", "Vendor Agreement. This contract shall automatically renew for successive 12-month terms unless cancelled. Client agrees to defend and indemnify Vendor from any and all claims with unlimited liability. All deliverables are work made for hire and Client assigns all right, title, and interest. Client shall not compete in similar business for 24 months. Vendor may terminate without cause at sole discretion."),
    ("Freelance NDA (Balanced)", "Mutual Non-Disclosure Agreement. Both parties shall keep Confidential Information strictly confidential for 2 years. Limit of liability shall not exceed $5,000. Either party may terminate upon 30 days written notice. Governing law: Karnataka, India."),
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
        c.execute("CREATE TABLE IF NOT EXISTS audits (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, contract_text TEXT, risk_score INT, grade TEXT, findings_json TEXT, created_at TEXT)")
        if c.execute("SELECT COUNT(*) FROM audits").fetchone()[0]==0:
            for t,txt in SEEDS: save_audit(t,txt,db_path,conn=c)
        c.commit()
def save_audit(title, text, db_path=DB_PATH, conn=None):
    res=analyze_contract(text); ts=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())
    own=conn is None; c=conn or connect(db_path)
    try:
        cur=c.execute("INSERT INTO audits (title,contract_text,risk_score,grade,findings_json,created_at) VALUES (?,?,?,?,?,?)",
                      (title,text,res["risk_score"],res["grade"],json.dumps(res["findings"]),ts))
        if own: c.commit()
        return {"id":cur.lastrowid,"title":title,**res}
    finally:
        if own: c.close()
def list_audits(db_path=DB_PATH):
    with _db_tx(db_path) as c:
        return [dict(r) for r in c.execute("SELECT id,title,risk_score,grade,created_at FROM audits ORDER BY id DESC").fetchall()]
def delete_audit(aid: int, db_path=DB_PATH) -> bool:
    with _db_tx(db_path) as c:
        cur=c.execute("DELETE FROM audits WHERE id = ?", (aid,))
        c.commit()
        return cur.rowcount > 0
