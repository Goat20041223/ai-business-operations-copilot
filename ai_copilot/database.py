"""Tiny SQLite layer that logs activity and stores cleaning runs.

SQLite ships with Python (no install needed) and saves everything in a single
file at data/copilot.db. This gives the project a real database story without
any setup.
"""

from __future__ import annotations

import io
import os
import sqlite3
from datetime import datetime

import pandas as pd

DB_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
DB_PATH = os.path.join(DB_DIR, "copilot.db")


def _connect() -> sqlite3.Connection:
    os.makedirs(DB_DIR, exist_ok=True)
    return sqlite3.connect(DB_PATH)


def init_db() -> None:
    """Create tables if they do not exist yet. Safe to call repeatedly."""
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS activity (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                created   TEXT NOT NULL,
                action    TEXT NOT NULL,
                detail    TEXT
            )
            """
        )
        conn.commit()


def log_event(action: str, detail: str = "") -> None:
    """Record one activity row (e.g. an upload or a cleaning run)."""
    init_db()
    with _connect() as conn:
        conn.execute(
            "INSERT INTO activity (created, action, detail) VALUES (?, ?, ?)",
            (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), action, detail),
        )
        conn.commit()


def get_history(limit: int = 50) -> pd.DataFrame:
    """Return recent activity as a DataFrame (newest first)."""
    init_db()
    with _connect() as conn:
        return pd.read_sql_query(
            "SELECT created, action, detail FROM activity "
            "ORDER BY id DESC LIMIT ?",
            conn,
            params=(limit,),
        )


def clear_history() -> None:
    init_db()
    with _connect() as conn:
        conn.execute("DELETE FROM activity")
        conn.commit()


# --------------------------------------------------------------------------- #
# Report export helpers (return bytes so Streamlit can offer a download)
# --------------------------------------------------------------------------- #
def to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


def to_excel_bytes(df: pd.DataFrame, sheet_name: str = "report") -> bytes:
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name)
    return buffer.getvalue()
