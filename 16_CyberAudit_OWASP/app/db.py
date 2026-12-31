"""SQLite persistence for CyberAudit OWASP scan history."""
from __future__ import annotations
import contextlib, json, os, sqlite3, time
from typing import Any
from app.engine import scan_code

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "cyberaudit.db")

SEEDS = [
    ("Auth Login Handler (Python)", 'import hashlib, os\nAPI_KEY = "sk-live-9f8e7d6c5b4a3z2y1x0w9v8u"\ndef login(u, p):\n    h = hashlib.md5(p.encode()).hexdigest()\n    cur.execute(f"SELECT * FROM users WHERE name=\'{u}\'")\n    return eval(u)'),
    ("Report Generator (Command Inj)", 'import subprocess\ndef pdf(name):\n    subprocess.run("wkhtmltopdf " + name, shell=True)\n    return os.system("ls " + name)'),
    ("Frontend Renderer (XSS)", 'function render(user) {\n    el.innerHTML = "<b>" + user.bio + "</b>";\n    document.write(user.name);\n}'),
    ("Config Loader (Insecure Deser)", 'import pickle, yaml\ndef load(raw):\n    cfg = yaml.load(raw)\n    return pickle.loads(raw)'),
    ("Clean Parameterized API (Safe)", 'import hashlib, json\ndef login(cur, user, token):\n    digest = hashlib.sha256(token.encode()).hexdigest()\n    cur.execute("SELECT id FROM users WHERE username = ?", (user,))\n    return json.dumps({"ok": True, "hash": digest})'),
]

def connect(db_path: str = DB_PATH) -> sqlite3.Connection:
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    c = sqlite3.connect(db_path)
    c.row_factory = sqlite3.Row
    return c

@contextlib.contextmanager
def _db_tx(db_path: str):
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
    with _db_tx(db_path) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            label TEXT NOT NULL,
            code_text TEXT NOT NULL,
            lines_scanned INT NOT NULL,
            finding_count INT NOT NULL,
            security_score INT NOT NULL,
            grade TEXT NOT NULL,
            findings_json TEXT NOT NULL,
            created_at TEXT NOT NULL)""")
        if c.execute("SELECT COUNT(*) FROM scans").fetchone()[0] == 0:
            for lbl, snippet in SEEDS:
                save_scan(lbl, snippet, db_path, conn=c)

def save_scan(label: str, code: str, db_path: str = DB_PATH, conn: sqlite3.Connection | None = None) -> dict[str, Any]:
    res = scan_code(code)
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    lbl = (label or "Untitled Snippet").strip()[:120]
    own = conn is None
    c = conn or connect(db_path)
    try:
        cur = c.execute(
            "INSERT INTO scans (label,code_text,lines_scanned,finding_count,security_score,grade,findings_json,created_at) VALUES (?,?,?,?,?,?,?,?)",
            (lbl, code, res["lines_scanned"], res["finding_count"], res["security_score"], res["grade"], json.dumps(res["findings"]), ts),
        )
        if own:
            c.commit()
        return {"id": cur.lastrowid, "label": lbl, "created_at": ts, **res}
    finally:
        if own:
            c.close()

def list_scans(db_path: str = DB_PATH) -> list[dict[str, Any]]:
    with _db_tx(db_path) as c:
        return [dict(r) for r in c.execute("SELECT id,label,lines_scanned,finding_count,security_score,grade,created_at FROM scans ORDER BY id DESC").fetchall()]

def delete_scan(sid: int, db_path: str = DB_PATH) -> bool:
    with _db_tx(db_path) as c:
        cur = c.execute("DELETE FROM scans WHERE id = ?", (sid,))
        return cur.rowcount > 0
