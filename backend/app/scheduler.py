"""Persistent scheduler. Due actions become approval requests; they never run unattended."""
import json
from datetime import datetime, timedelta, timezone
from .database import connect, initialize, create_task

ALLOWED = {"launch_app","open_folder","browser_open_url","pc_click","pc_type","pc_hotkey"}

def _now():
    return datetime.now(timezone.utc)

def initialize_scheduler():
    initialize()
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS scheduled_jobs(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            task_type TEXT NOT NULL,
            payload TEXT NOT NULL,
            run_at TEXT NOT NULL,
            repeat_rule TEXT NOT NULL DEFAULT 'none',
            enabled INTEGER NOT NULL DEFAULT 1,
            last_queued_at TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")

def create_schedule(title: str, task_type: str, payload: dict, run_at: str, repeat_rule: str):
    initialize_scheduler()
    if task_type not in ALLOWED:
        raise ValueError("Oppgavetypen kan ikke planlegges.")
    if repeat_rule not in {"none","daily","weekly"}:
        raise ValueError("Gjentakelsen må være ingen, daglig eller ukentlig.")
    try:
        parsed = datetime.fromisoformat(run_at.replace("Z","+00:00"))
    except ValueError as exc:
        raise ValueError("Tidspunktet må være ISO 8601.") from exc
    if parsed.tzinfo is None:
        raise ValueError("Tidspunktet må inkludere tidssone.")
    if parsed <= _now():
        raise ValueError("Velg et tidspunkt i fremtiden.")
    with connect() as db:
        cur=db.execute("INSERT INTO scheduled_jobs(title,task_type,payload,run_at,repeat_rule) VALUES(?,?,?,?,?)",
                       (title[:160],task_type,json.dumps(payload,ensure_ascii=False),parsed.astimezone(timezone.utc).isoformat(),repeat_rule))
        row=db.execute("SELECT * FROM scheduled_jobs WHERE id=?",(cur.lastrowid,)).fetchone()
        return dict(row)

def list_schedules():
    initialize_scheduler()
    with connect() as db:
        return [dict(r) for r in db.execute("SELECT * FROM scheduled_jobs ORDER BY run_at LIMIT 100").fetchall()]

def cancel_schedule(job_id:int):
    initialize_scheduler()
    with connect() as db:
        cur=db.execute("UPDATE scheduled_jobs SET enabled=0 WHERE id=? AND enabled=1",(job_id,))
        return cur.rowcount>0

def queue_due_schedules():
    initialize_scheduler()
    now=_now()
    with connect() as db:
        rows=db.execute("SELECT * FROM scheduled_jobs WHERE enabled=1 AND run_at<=?",(now.isoformat(),)).fetchall()
    queued=0
    for row in rows:
        job=dict(row)
        try:
            create_task(job["task_type"],"Planlagt: "+job["title"],job["payload"])
            queued+=1
        except Exception:
            continue
        with connect() as db:
            if job["repeat_rule"]=="none":
                db.execute("UPDATE scheduled_jobs SET enabled=0,last_queued_at=? WHERE id=?",(now.isoformat(),job["id"]))
            else:
                interval=timedelta(days=1 if job["repeat_rule"]=="daily" else 7)
                old=datetime.fromisoformat(job["run_at"])
                next_run=old
                while next_run<=now:
                    next_run+=interval
                db.execute("UPDATE scheduled_jobs SET run_at=?,last_queued_at=? WHERE id=?",(next_run.isoformat(),now.isoformat(),job["id"]))
    return queued
