"""SQLite storage. Only REDACTED text is stored (never the original file)."""
from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path

DB_PATH = os.getenv("HIREFLOW_DB", str(Path(__file__).resolve().parents[1] / "data" / "hireflow.db"))


def _conn() -> sqlite3.Connection:
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init() -> None:
    with _conn() as c:
        c.execute("CREATE TABLE IF NOT EXISTS job (id INTEGER PRIMARY KEY CHECK (id = 1), data TEXT NOT NULL)")
        c.execute("""CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, text TEXT NOT NULL,
            result TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")


def job_exists() -> bool:
    with _conn() as c:
        return c.execute("SELECT 1 FROM job WHERE id = 1").fetchone() is not None


def get_job(default: dict) -> dict:
    with _conn() as c:
        row = c.execute("SELECT data FROM job WHERE id = 1").fetchone()
    return json.loads(row["data"]) if row else dict(default)


def set_job(job: dict) -> None:
    with _conn() as c:
        c.execute("INSERT INTO job (id, data) VALUES (1, ?) ON CONFLICT(id) DO UPDATE SET data = excluded.data",
                  (json.dumps(job),))


def add_candidate(name: str, text: str, result: dict) -> int:
    with _conn() as c:
        cur = c.execute("INSERT INTO candidates (name, text, result) VALUES (?, ?, ?)",
                        (name, text, json.dumps(result)))
        return int(cur.lastrowid)


def list_candidates(with_text: bool = False) -> list[dict]:
    with _conn() as c:
        rows = c.execute("SELECT * FROM candidates ORDER BY id").fetchall()
    out = []
    for r in rows:
        d = {"id": r["id"], "name": r["name"], "created_at": r["created_at"], "result": json.loads(r["result"])}
        if with_text:
            d["text"] = r["text"]
        out.append(d)
    return out


def update_result(cid: int, result: dict) -> None:
    with _conn() as c:
        c.execute("UPDATE candidates SET result = ? WHERE id = ?", (json.dumps(result), cid))


def delete_candidate(cid: int) -> bool:
    with _conn() as c:
        return c.execute("DELETE FROM candidates WHERE id = ?", (cid,)).rowcount > 0


def clear_candidates() -> None:
    with _conn() as c:
        c.execute("DELETE FROM candidates")
