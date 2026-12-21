"""Explicit, persistent permission grants for local JARVIS capabilities.

All capabilities are denied by default. The desktop UI is the consent surface;
high-impact actions still require a separate task approval.
"""
from .database import get_setting, set_setting, connect

PERMISSIONS = [
    {"id":"pc_control","name":"Mus og tastatur","description":"La JARVIS be om å klikke, skrive og bruke godkjente hurtigtaster.","risk":"high"},
    {"id":"screen_read","name":"Skjermlesing","description":"La JARVIS lese skjerminnhold når skjermforståelse er implementert.","risk":"high"},
    {"id":"browser_control","name":"Nettleser","description":"La JARVIS styre nettleseren gjennom godkjente nettleserhandlinger.","risk":"high"},
    {"id":"files_access","name":"Filer og mapper","description":"Utvidet filtilgang utenfor JARVIS sitt eget arbeidsområde.","risk":"high"},
    {"id":"social_publish","name":"Sosiale medier","description":"Klargjøre publisering via offisielle integrasjoner. Hver publisering krever egen godkjenning.","risk":"high"},
]

def is_granted(permission_id: str) -> bool:
    return get_setting("permission:" + permission_id, "0") == "1"

def set_grant(permission_id: str, enabled: bool) -> dict:
    known = next((item for item in PERMISSIONS if item["id"] == permission_id), None)
    if known is None:
        raise ValueError("Ukjent tillatelse.")
    set_setting("permission:" + permission_id, "1" if enabled else "0")
    with connect() as db:
        db.execute("INSERT INTO audit_events(event_type, target, details) VALUES(?, ?, ?)", ("permission.granted" if enabled else "permission.revoked", permission_id, known["name"]))
    return {**known, "granted": bool(enabled)}

def list_permissions() -> list[dict]:
    return [{**item, "granted": is_granted(item["id"])} for item in PERMISSIONS]
