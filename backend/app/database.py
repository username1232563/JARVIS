"""Small local SQLite store for durable JARVIS preferences."""

import os
import sqlite3
import threading
from pathlib import Path

from .workspace import create_text_file
from .app_launcher import launch_approved_app, open_approved_folder
from .skills import list_skill_definitions

_INITIALIZE_LOCK = threading.Lock()
_INITIALIZED_PATHS: set[str] = set()

def database_path() -> Path:
    base = Path(os.getenv("LOCALAPPDATA", Path.home())) / "JARVIS"
    base.mkdir(parents=True, exist_ok=True)
    return base / "jarvis.db"

def connect() -> sqlite3.Connection:
    connection = sqlite3.connect(database_path(), timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout = 10000")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA synchronous = NORMAL")
    return connection

def initialize() -> None:
    path = str(database_path())
    if path in _INITIALIZED_PATHS:
        return
    with _INITIALIZE_LOCK:
        if path in _INITIALIZED_PATHS:
            return
        with connect() as db:
            db.execute("PRAGMA journal_mode = WAL")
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
            db.execute("""
                CREATE TABLE IF NOT EXISTS memory_metadata (
                    note_id INTEGER PRIMARY KEY REFERENCES memory_notes(id) ON DELETE CASCADE,
                    pinned INTEGER NOT NULL DEFAULT 0 CHECK(pinned IN (0, 1)),
                    tags_json TEXT NOT NULL DEFAULT '[]'
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS skills (
                    skill_id TEXT PRIMARY KEY,
                    enabled INTEGER NOT NULL DEFAULT 1 CHECK(enabled IN (0, 1)),
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS audit_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    target TEXT NOT NULL,
                    details TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
            for skill in list_skill_definitions():
                db.execute(
                    "INSERT OR IGNORE INTO skills(skill_id, enabled) VALUES(?, ?)",
                    (skill["id"], 1 if skill.get("id") not in {"pc_status", "app_launcher"} else 0),
                )
            db.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('awaiting_approval', 'completed', 'cancelled', 'failed')),
                    result TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
    
        _INITIALIZED_PATHS.add(path)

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

def get_chat_memory_notes(limit: int = 12) -> list[dict]:
    """Fetch only the most recent notes needed for a chat prompt."""
    initialize()
    safe_limit = max(1, min(int(limit), 30))
    with connect() as db:
        enabled = db.execute("SELECT enabled FROM skills WHERE skill_id = 'memory_notes'").fetchone()
        if enabled is None or not enabled["enabled"]:
            return []
        rows = db.execute(
            """SELECT n.content FROM memory_notes n
               LEFT JOIN memory_metadata m ON m.note_id = n.id
               ORDER BY COALESCE(m.pinned, 0) DESC, n.id DESC LIMIT ?""",
            (safe_limit,),
        ).fetchall()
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


def create_task(task_type: str, title: str, payload: str) -> dict:
    """Persist a proposed task. New tasks always require explicit approval."""
    initialize()
    with connect() as db:
        cursor = db.execute(
            "INSERT INTO tasks(task_type, title, payload, status) VALUES(?, ?, ?, 'awaiting_approval')",
            (task_type, title.strip(), payload),
        )
        row = db.execute("SELECT * FROM tasks WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return dict(row)


def list_tasks() -> list[dict]:
    initialize()
    with connect() as db:
        rows = db.execute("SELECT * FROM tasks ORDER BY id DESC LIMIT 100").fetchall()
        return [dict(row) for row in rows]


def approve_task(task_id: int) -> dict | None:
    """Execute only the built-in save_memory_note action, once, in one transaction."""
    import json
    initialize()
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if row is None:
            return None
        if row["status"] != "awaiting_approval":
            raise ValueError("Oppgaven venter ikke på godkjenning.")
        payload = json.loads(row["payload"])
        skill_id = "memory_notes" if row["task_type"] == "save_memory_note" else "workspace_files" if row["task_type"] == "create_workspace_file" else "app_launcher" if row["task_type"] in {"launch_app", "open_folder"} else "pc_control" if row["task_type"].startswith("pc_") else None
        skill = db.execute("SELECT enabled FROM skills WHERE skill_id = ?", (skill_id,)).fetchone() if skill_id and not row["task_type"].startswith("pc_") else None
        if not row["task_type"].startswith("pc_") and row["task_type"] != "browser_open_url" and (skill is None or not skill["enabled"]):
            raise ValueError("Denne ferdigheten er deaktivert eller ikke registrert.")
        if row["task_type"] == "save_memory_note":
            content = payload.get("content")
            if not isinstance(content, str) or not content.strip():
                raise ValueError("Oppgaven mangler gyldig innhold.")
            db.execute("INSERT INTO memory_notes(content) VALUES(?)", (content.strip(),))
            result = "Notatet ble lagret i JARVIS-hukommelsen."
        elif row["task_type"] == "create_workspace_file":
            file_info = create_text_file(payload.get("filename"), payload.get("content"))
            result = f"Opprettet {file_info['name']} i JARVIS-arbeidsområdet."
        elif row["task_type"] == "launch_app":
            app_id = payload.get("app_id")
            if not isinstance(app_id, str):
                raise ValueError("Oppgaven mangler en gyldig program-ID.")
            launched = launch_approved_app(app_id)
            result = "Åpnet " + launched["name"] + "."
        elif row["task_type"] == "open_folder":
            folder_id = payload.get("folder_id")
            if not isinstance(folder_id, str):
                raise ValueError("Oppgaven mangler en gyldig mappe-ID.")
            opened = open_approved_folder(folder_id)
            result = "Åpnet mappen " + opened["name"] + "."
        elif row["task_type"] in {"pc_click", "pc_type", "pc_hotkey"}:
            from .pc_control import execute
            result = execute(payload)
        elif row["task_type"] == "browser_open_url":
            from urllib.parse import urlparse
            import webbrowser
            from .permissions import is_granted
            url = payload.get("url")
            parsed = urlparse(url if isinstance(url, str) else "")
            if not is_granted("browser_control"):
                raise PermissionError("Nettleser-tillatelsen er ikke godkjent.")
            if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.username or parsed.password:
                raise ValueError("Bare vanlige HTTP/HTTPS-nettadresser støttes.")
            if not webbrowser.open(url, new=2):
                raise RuntimeError("Kunne ikke åpne standardnettleseren.")
            result = "Åpnet nettsiden i standardnettleseren."
        else:
            raise ValueError("Denne oppgavetypen støttes ikke.")
        db.execute(
            "UPDATE tasks SET status = 'completed', result = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (result, task_id),
        )
        db.execute(
            "INSERT INTO audit_events(event_type, target, details) VALUES(?, ?, ?)",
            ("task.completed", str(task_id), row["task_type"]),
        )
        updated = db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        return dict(updated)


def cancel_task(task_id: int) -> dict | None:
    initialize()
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if row is None:
            return None
        if row["status"] != "awaiting_approval":
            raise ValueError("Bare oppgaver som venter på godkjenning kan avbrytes.")
        db.execute(
            "UPDATE tasks SET status = 'cancelled', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (task_id,),
        )
        db.execute(
            "INSERT INTO audit_events(event_type, target, details) VALUES(?, ?, ?)",
            ("task.cancelled", str(task_id), row["task_type"]),
        )
        updated = db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        return dict(updated)


def list_skills() -> list[dict]:
    from .skills import list_skill_definitions
    initialize()
    with connect() as db:
        states = {row["skill_id"]: bool(row["enabled"]) for row in db.execute("SELECT skill_id, enabled FROM skills")}
    return [{**skill, "enabled": states.get(skill["id"], False)} for skill in list_skill_definitions()]


def set_skill_enabled(skill_id: str, enabled: bool) -> dict | None:
    from .skills import get_skill
    if get_skill(skill_id) is None:
        return None
    initialize()
    with connect() as db:
        previous = db.execute("SELECT enabled FROM skills WHERE skill_id = ?", (skill_id,)).fetchone()
        db.execute("UPDATE skills SET enabled = ?, updated_at = CURRENT_TIMESTAMP WHERE skill_id = ?", (1 if enabled else 0, skill_id))
        if previous is None or bool(previous["enabled"]) != enabled:
            db.execute(
                "INSERT INTO audit_events(event_type, target, details) VALUES(?, ?, ?)",
                ("skill.enabled" if enabled else "skill.disabled", skill_id, "Changed from dashboard"),
            )
    return next((item for item in list_skills() if item["id"] == skill_id), None)


def is_skill_enabled(skill_id: str) -> bool:
    initialize()
    with connect() as db:
        row = db.execute("SELECT enabled FROM skills WHERE skill_id = ?", (skill_id,)).fetchone()
        return bool(row["enabled"]) if row else False


def list_audit_events(limit: int = 100) -> list[dict]:
    initialize()
    safe_limit = max(1, min(int(limit), 200))
    with connect() as db:
        rows = db.execute(
            "SELECT id, event_type, target, details, created_at FROM audit_events ORDER BY id DESC LIMIT ?",
            (safe_limit,),
        ).fetchall()
        return [dict(row) for row in rows]
