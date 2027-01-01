"""SQLite storage for LearnLoop SM2."""
from __future__ import annotations
import contextlib
import os, sqlite3, time
from app.engine import bkt_update, sm2_update
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "learnloop.db")
SEEDS = [
    ("Algorithms", "What is the time complexity of binary search?", "O(log n) by halving the search space each step."),
    ("Machine Learning", "Why add L2 regularization (Ridge)?", "Penalizes large weights to reduce variance and prevent overfitting."),
    ("DBMS", "What does ACID stand for?", "Atomicity, Consistency, Isolation, Durability."),
    ("Networks", "Difference between TCP and UDP?", "TCP is connection-oriented & reliable; UDP is connectionless & low-latency."),
    ("OS", "What are the 4 Coffman deadlock conditions?", "Mutual Exclusion, Hold & Wait, No Preemption, Circular Wait."),
    ("Cybersecurity", "What does SHA-256 guarantee?", "Deterministic 256-bit one-way cryptographic digest with collision resistance."),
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
        c.execute("CREATE TABLE IF NOT EXISTS cards (id INTEGER PRIMARY KEY AUTOINCREMENT, topic TEXT, front TEXT, back TEXT, reps INT DEFAULT 0, interval_days INT DEFAULT 1, ease REAL DEFAULT 2.5, mastery REAL DEFAULT 0.25, reviews INT DEFAULT 0, last_review TEXT)")
        if c.execute("SELECT COUNT(*) FROM cards").fetchone()[0]==0:
            c.executemany("INSERT INTO cards (topic,front,back) VALUES (?,?,?)", SEEDS)
        c.commit()
def list_cards(db_path=DB_PATH):
    with _db_tx(db_path) as c: return [dict(r) for r in c.execute("SELECT * FROM cards ORDER BY mastery ASC, id ASC").fetchall()]
def add_card(topic, front, back, db_path=DB_PATH):
    with _db_tx(db_path) as c:
        cur=c.execute("INSERT INTO cards (topic,front,back) VALUES (?,?,?)", (topic.strip(), front.strip(), back.strip())); c.commit()
        return dict(c.execute("SELECT * FROM cards WHERE id=?", (cur.lastrowid,)).fetchone())
def review_card(cid: int, quality: int, db_path=DB_PATH):
    with _db_tx(db_path) as c:
        row=c.execute("SELECT * FROM cards WHERE id=?", (cid,)).fetchone()
        if not row: raise KeyError("Card not found")
        sm=sm2_update(row["reps"], row["interval_days"], row["ease"], quality)
        mk=bkt_update(row["mastery"], quality >= 3)
        ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        c.execute("UPDATE cards SET reps=?, interval_days=?, ease=?, mastery=?, reviews=reviews+1, last_review=? WHERE id=?",
                  (sm["reps"], sm["interval_days"], sm["ease"], mk, ts, cid)); c.commit()
        return dict(c.execute("SELECT * FROM cards WHERE id=?", (cid,)).fetchone())
def delete_card(cid: int, db_path=DB_PATH) -> bool:
    with _db_tx(db_path) as c:
        cur=c.execute("DELETE FROM cards WHERE id = ?", (cid,))
        c.commit()
        return cur.rowcount > 0
