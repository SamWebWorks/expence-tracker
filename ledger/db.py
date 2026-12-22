from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    spent_on TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('expense', 'income')),
    category TEXT NOT NULL,
    amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
CREATE INDEX IF NOT EXISTS idx_expenses_date ON expenses (spent_on);
CREATE INDEX IF NOT EXISTS idx_expenses_kind ON expenses (kind);
"""


def open_conn(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA busy_timeout=5000;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


@contextmanager
def tx(db_path: Path):
    conn = open_conn(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def add_entry(
    db_path: Path,
    spent_on: str,
    category: str,
    amount_paise: int,
    note: str,
    kind: str = "expense",
) -> int:
    kind_norm = kind.strip().lower()
    if kind_norm not in ("expense", "income"):
        raise ValueError("Type must be expense or income")
    with tx(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO expenses (spent_on, kind, category, amount_paise, note) VALUES (?, ?, ?, ?, ?)",
            (spent_on, kind_norm, category.strip().lower(), amount_paise, note.strip()),
        )
        return int(cur.lastrowid)


def list_entries(db_path: Path, month: str | None = None) -> list[sqlite3.Row]:
    with tx(db_path) as conn:
        if month:
            return conn.execute(
                "SELECT * FROM expenses WHERE spent_on LIKE ? ORDER BY spent_on DESC, id DESC",
                (f"{month}-%",),
            ).fetchall()
        return conn.execute("SELECT * FROM expenses ORDER BY spent_on DESC, id DESC").fetchall()


def backup_db(db_path: Path, dest_path: Path) -> None:
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    src = open_conn(db_path)
    dst = sqlite3.connect(dest_path)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()