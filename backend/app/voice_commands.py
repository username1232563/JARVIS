"""Deterministic voice intents for the small, approval-gated PC action allowlist."""

import re

APP_ALIASES = {
    "kalkulator": ("calculator", "Kalkulator"),
    "calculator": ("calculator", "Kalkulator"),
    "notisblokk": ("notepad", "Notisblokk"),
    "notepad": ("notepad", "Notisblokk"),
    "paint": ("paint", "Paint"),
    "maling": ("paint", "Paint"),
    "filutforsker": ("explorer", "Filutforsker"),
    "explorer": ("explorer", "Filutforsker"),
    "file explorer": ("explorer", "Filutforsker"),
}
FOLDER_ALIASES = {
    "skrivebord": ("desktop", "Skrivebord"),
    "desktop": ("desktop", "Skrivebord"),
    "dokumenter": ("documents", "Dokumenter"),
    "documents": ("documents", "Dokumenter"),
    "nedlastinger": ("downloads", "Nedlastinger"),
    "downloads": ("downloads", "Nedlastinger"),
}


def parse_local_action(text: str) -> dict | None:
    """Recognize only exact, low-risk open/start requests; never interpret arbitrary commands."""
    normalized = re.sub(r"[!?.,]+$", "", " ".join((text or "").lower().split())).strip()
    normalized = re.sub(r"^(?:hei jarvis[, ]+)?", "", normalized)
    normalized = re.sub(r"^(?:(?:kan du|vær så snill å|please)\s+)", "", normalized)
    match = re.fullmatch(r"(?:åpne|start|open|launch)\s+(.+)", normalized)
    if not match:
        return None
    target = match.group(1).strip()
    if target.startswith("programmet "):
        target = target[len("programmet "):]
    if target in APP_ALIASES:
        app_id, name = APP_ALIASES[target]
        return {"task_type": "launch_app", "title": "Åpne program: " + name, "payload": {"app_id": app_id, "app_name": name}}
    if target in FOLDER_ALIASES:
        folder_id, name = FOLDER_ALIASES[target]
        return {"task_type": "open_folder", "title": "Åpne mappe: " + name, "payload": {"folder_id": folder_id, "folder_name": name}}
    return None
