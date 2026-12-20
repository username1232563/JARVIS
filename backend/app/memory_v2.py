"""Searchable, tagged local memory metadata for JARVIS."""
import json
from .database import connect, initialize


def _ensure_schema() -> None:
    initialize()
    with connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS memory_metadata (
                note_id INTEGER PRIMARY KEY REFERENCES memory_notes(id) ON DELETE CASCADE,
                pinned INTEGER NOT NULL DEFAULT 0 CHECK(pinned IN (0, 1)),
                tags_json TEXT NOT NULL DEFAULT '[]'
            )
        """)


def list_notes() -> list[dict]:
    _ensure_schema()
    with connect() as db:
        rows = db.execute("""
            SELECT n.id, n.content, n.created_at,
                   COALESCE(m.pinned, 0) AS pinned,
                   COALESCE(m.tags_json, '[]') AS tags_json
            FROM memory_notes n
            LEFT JOIN memory_metadata m ON m.note_id = n.id
            ORDER BY COALESCE(m.pinned, 0) DESC, n.id DESC
        """).fetchall()
    return [
        {"id": row["id"], "content": row["content"], "created_at": row["created_at"],
         "pinned": bool(row["pinned"]), "tags": json.loads(row["tags_json"])}
        for row in rows
    ]


def search_notes(query: str) -> list[dict]:
    query = query.strip()
    if not query or len(query) > 100:
        raise ValueError("Søket må være mellom 1 og 100 tegn.")
    return [
        note for note in list_notes()
        if query.casefold() in note["content"].casefold()
        or any(query.casefold() in tag.casefold() for tag in note["tags"])
    ]


def update_metadata(note_id: int, tags: list[str], pinned: bool) -> dict | None:
    _ensure_schema()
    clean_tags = []
    for tag in tags[:10]:
        if not isinstance(tag, str):
            raise ValueError("Etiketter må være tekst.")
        value = tag.strip()[:24]
        if value and value.casefold() not in {item.casefold() for item in clean_tags}:
            clean_tags.append(value)
    with connect() as db:
        exists = db.execute("SELECT id FROM memory_notes WHERE id = ?", (note_id,)).fetchone()
        if not exists:
            return None
        db.execute("""
            INSERT INTO memory_metadata(note_id, pinned, tags_json) VALUES(?, ?, ?)
            ON CONFLICT(note_id) DO UPDATE SET pinned=excluded.pinned, tags_json=excluded.tags_json
        """, (note_id, 1 if pinned else 0, json.dumps(clean_tags, ensure_ascii=False)))
    return next((note for note in list_notes() if note["id"] == note_id), None)
