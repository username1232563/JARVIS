"""Allowlisted Windows application and folder launcher; no shell or user-supplied commands."""
import os
import shutil
import subprocess
from pathlib import Path

APPROVED_APPS = {
    "notepad": {"id": "notepad", "name": "Notisblokk", "executable": "notepad.exe"},
    "calculator": {"id": "calculator", "name": "Kalkulator", "executable": "calc.exe"},
    "paint": {"id": "paint", "name": "Paint", "executable": "mspaint.exe"},
    "explorer": {"id": "explorer", "name": "Filutforsker", "executable": "explorer.exe"},
}

APPROVED_FOLDERS = {
    "desktop": {"id": "desktop", "name": "Skrivebord", "path": lambda: Path.home() / "Desktop"},
    "documents": {"id": "documents", "name": "Dokumenter", "path": lambda: Path.home() / "Documents"},
    "downloads": {"id": "downloads", "name": "Nedlastinger", "path": lambda: Path.home() / "Downloads"},
}


def list_approved_apps() -> list[dict]:
    return [
        {"id": app["id"], "name": app["name"], "available": shutil.which(app["executable"]) is not None}
        for app in APPROVED_APPS.values()
    ]


def launch_approved_app(app_id: str) -> dict:
    if os.name != "nt":
        raise RuntimeError("Appstarter er bare tilgjengelig i Windows desktop-appen.")
    app = APPROVED_APPS.get(app_id)
    if app is None:
        raise ValueError("Dette programmet er ikke på JARVIS sin godkjente liste.")
    executable = shutil.which(app["executable"])
    if not executable:
        raise FileNotFoundError(f"Fant ikke {app['name']} på denne PC-en.")
    subprocess.Popen([executable], shell=False, close_fds=True)
    return {"id": app["id"], "name": app["name"], "status": "launched"}


def list_approved_folders() -> list[dict]:
    return [
        {"id": folder["id"], "name": folder["name"], "available": folder["path"]().is_dir()}
        for folder in APPROVED_FOLDERS.values()
    ]


def open_approved_folder(folder_id: str) -> dict:
    if os.name != "nt":
        raise RuntimeError("Mappeåpning er bare tilgjengelig i Windows desktop-appen.")
    folder = APPROVED_FOLDERS.get(folder_id)
    if folder is None:
        raise ValueError("Denne mappen er ikke på JARVIS sin godkjente liste.")
    path = folder["path"]()
    if not path.is_dir():
        raise FileNotFoundError(f"Fant ikke mappen {folder['name']}.")
    subprocess.Popen(["explorer.exe", str(path)], shell=False, close_fds=True)
    return {"id": folder["id"], "name": folder["name"], "status": "opened"}
