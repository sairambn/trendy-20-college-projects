"""SQLite persistence for PromptBench LLM evaluation runs."""
from __future__ import annotations
import contextlib, os, sqlite3, time
from app.engine import evaluate_response

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "promptbench.db")
SEEDS = [
    ("Solar ROI RAG v2 (Grounded)", "Summarize ROI strictly from context.", "Chennai solar microgrid achieved 22.4% IRR and reduced peak evening draw by 38% in 2026.", "The Chennai solar microgrid reached 22.4% IRR and cut peak evening draw by 38% in 2026.", "The solar microgrid achieved 22.4% IRR and reduced peak evening draw by 38% in 2026."),
    ("Hallucinated Answer (Bad)", "Summarize solar results.", "Chennai solar microgrid achieved 22.4% IRR.", "Solar panels generated 95% fusion energy on Mars using quantum hydrogen.", "Chennai solar microgrid achieved 22.4% IRR."),
    ("Clinical Triage RAG v1", "Extract NEWS2 tier.", "Patient SpO2 91%, HR 122, SBP 88 yields NEWS2 score 9 triggering ESI-1 resuscitation.", "NEWS2 score is 9, triggering ESI-1 resuscitation alert.", "NEWS2 score 9 triggers ESI-1 resuscitation."),
    ("Legal Summary Check", "Flag liability risk.", "Vendor indemnity includes unlimited liability and 24-month auto-renewal.", "Contract contains unlimited liability and 24-month auto-renewal clauses.", "Flagged unlimited liability and auto-renewal."),
    ("Partial Match Test", "State key metric.", "Model AUC reached 0.94 on balanced validation split.", "AUC was 0.94.", "Model achieved 0.94 AUC on validation split."),
]

def connect(db_path=DB_PATH):
    os.makedirs(os.path.dirname(db_path), exist_ok=True); c = sqlite3.connect(db_path); c.row_factory = sqlite3.Row; return c
@contextlib.contextmanager
def _db_tx(db_path):
    c = connect(db_path)
    try: yield c; c.commit()
    except Exception: c.rollback(); raise
    finally: c.close()
def init_db(db_path=DB_PATH):
    with _db_tx(db_path) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS evaluations (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, rouge1_f1_pct REAL, groundedness_pct REAL, hallucination_risk_pct REAL, rubric_score REAL, input_tokens INT, output_tokens INT, created_at TEXT)""")
        if c.execute("SELECT COUNT(*) FROM evaluations").fetchone()[0] == 0:
            for nm, pr, ctx, rsp, exp in SEEDS: save_eval(nm, pr, ctx, rsp, exp, db_path, conn=c)
def save_eval(name, prompt, context, response, expected, db_path=DB_PATH, conn=None):
    res = evaluate_response(prompt, context, response, expected)
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    own = conn is None; c = conn or connect(db_path)
    try:
        cur = c.execute("INSERT INTO evaluations (name,rouge1_f1_pct,groundedness_pct,hallucination_risk_pct,rubric_score,input_tokens,output_tokens,created_at) VALUES (?,?,?,?,?,?,?,?)",
                        (name or "Prompt Eval", res["rouge1_f1_pct"], res["groundedness_pct"], res["hallucination_risk_pct"], res["rubric_score"], res["input_tokens"], res["output_tokens"], ts))
        if own: c.commit()
        return {"id": cur.lastrowid, "name": name, "created_at": ts, **res}
    finally:
        if own: c.close()
def list_evals(db_path=DB_PATH):
    with _db_tx(db_path) as c: return [dict(r) for r in c.execute("SELECT * FROM evaluations ORDER BY id DESC").fetchall()]
def delete_eval(eid: int, db_path=DB_PATH):
    with _db_tx(db_path) as c: return c.execute("DELETE FROM evaluations WHERE id = ?", (eid,)).rowcount > 0
