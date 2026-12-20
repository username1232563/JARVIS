"""Small local SQLite store for durable JARVIS preferences."""

import os
import sqlite3
from pathlib import Path

def database_path() -> Path:
    base = Path(os.getenv("LOCALAPPDATA", Path.home())) / "JARVIS"
    base.mkdir(parents=True, exist_ok=True)
    return base / "jarvis.db"

def connect() -> sqlite3.Connection:
    connection = sqlite3.connect(database_path(), timeout=10)
    connection.row_factory = sqlite3.Row
    return connection

def initialize() -> None:
    with connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS memory_notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

def get_setting(key: str, default: str) -> str:
    initialize()
    with connect() as db:
        row = db.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default

def set_setting(key: str, value: str) -> None:
    initialize()
    with connect() as db:
        db.execute(
            """INSERT INTO settings(key, value, updated_at) VALUES(?, ?, CURRENT_TIMESTAMP)
               ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=CURRENT_TIMESTAMP""",
            (key, value),
        )

def list_memory_notes() -> list[dict]:
    initialize()
    with connect() as db:
        rows = db.execute("SELECT id, content, created_at FROM memory_notes ORDER BY id DESC").fetchall()
        return [dict(row) for row in rows]

def add_memory_note(content: str) -> dict:
    initialize()
    with connect() as db:
        cursor = db.execute("INSERT INTO memory_notes(content) VALUES(?)", (content.strip(),))
        row = db.execute("SELECT id, content, created_at FROM memory_notes WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return dict(row)

def delete_memory_note(note_id: int) -> bool:
    initialize()
    with connect() as db:
        cursor = db.execute("DELETE FROM memory_notes WHERE id = ?", (note_id,))
        return cursor.rowcount > 0
