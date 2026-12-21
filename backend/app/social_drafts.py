"""Local social post drafts. Publishing requires a separately configured official provider."""
import json
from .database import connect, initialize

def initialize_social():
    initialize()
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS social_drafts(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            platform TEXT NOT NULL,
            video_path TEXT NOT NULL,
            caption TEXT NOT NULL,
            hashtags TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'draft',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")

def create_draft(platform:str,video_path:str,caption:str,hashtags:str):
    initialize_social()
    if platform not in {"tiktok","youtube_shorts","instagram_reels"}:
        raise ValueError("Plattformen støttes ikke.")
    if not video_path.strip() or len(video_path)>1000:
        raise ValueError("Velg en videofilbane.")
    if not caption.strip() or len(caption)>2200:
        raise ValueError("Beskrivelsen må være 1–2200 tegn.")
    if len(hashtags)>1000:
        raise ValueError("Hashtags-feltet er for langt.")
    with connect() as db:
        cur=db.execute("INSERT INTO social_drafts(platform,video_path,caption,hashtags) VALUES(?,?,?,?)",
                       (platform,video_path.strip(),caption.strip(),hashtags.strip()))
        return dict(db.execute("SELECT * FROM social_drafts WHERE id=?",(cur.lastrowid,)).fetchone())

def list_drafts():
    initialize_social()
    with connect() as db:
        return [dict(r) for r in db.execute("SELECT * FROM social_drafts ORDER BY id DESC LIMIT 100").fetchall()]

def delete_draft(draft_id:int):
    initialize_social()
    with connect() as db:
        cur=db.execute("DELETE FROM social_drafts WHERE id=? AND status='draft'",(draft_id,))
        return cur.rowcount>0
