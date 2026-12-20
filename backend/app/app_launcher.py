"""Allowlisted Windows application launcher; no shell or user-supplied commands."""
import os
import shutil
import subprocess

APPROVED_APPS = {
    "notepad": {"id": "notepad", "name": "Notisblokk", "executable": "notepad.exe"},
    "calculator": {"id": "calculator", "name": "Kalkulator", "executable": "calc.exe"},
    "paint": {"id": "paint", "name": "Paint", "executable": "mspaint.exe"},
    "explorer": {"id": "explorer", "name": "Filutforsker", "executable": "explorer.exe"},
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
