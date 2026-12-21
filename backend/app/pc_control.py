"""Small, allowlisted local mouse/keyboard adapter.

No shell, arbitrary scripts, key injection sequences, or unattended execution.
Every action is queued and separately approved by the user.
"""
from .database import get_setting
from .permissions import is_granted

ALLOWED_KEYS = {
    "enter","esc","tab","space","backspace","delete","up","down","left","right",
    "home","end","pageup","pagedown","ctrl","alt","shift","win",
    "a","c","v","x","z","y","s","f","t","w","r","n","p"
}

def status() -> dict:
    try:
        import pyautogui
        width, height = pyautogui.size()
        available = True
    except Exception:
        width, height, available = 0, 0, False
    return {
        "available": available,
        "permission_granted": is_granted("pc_control"),
        "stopped": get_setting("pc_control_stopped", "1") == "1",
        "screen": {"width": width, "height": height},
        "mode": "approval_required",
    }

def stop() -> dict:
    from .database import set_setting, connect
    set_setting("pc_control_stopped", "1")
    with connect() as db:
        db.execute("INSERT INTO audit_events(event_type, target, details) VALUES(?, ?, ?)", ("pc_control.stopped", "pc_control", "Emergency stop activated"))
    return status()

def resume() -> dict:
    from .database import set_setting, connect
    if not is_granted("pc_control"):
        raise PermissionError("Godkjenn Mus og tastatur før du starter PC-kontroll.")
    set_setting("pc_control_stopped", "0")
    with connect() as db:
        db.execute("INSERT INTO audit_events(event_type, target, details) VALUES(?, ?, ?)", ("pc_control.resumed", "pc_control", "PC control resumed by user"))
    return status()

def execute(action: dict) -> str:
    if not is_granted("pc_control"):
        raise PermissionError("Tillatelsen Mus og tastatur er ikke godkjent.")
    if get_setting("pc_control_stopped", "1") == "1":
        raise PermissionError("PC-kontroll er stoppet. Start den fra kontrollsenteret.")
    try:
        import pyautogui
    except ImportError as exc:
        raise RuntimeError("PC-kontroll mangler. Installer JARVIS-oppdateringen med pyautogui.") from exc

    pyautogui.FAILSAFE = True
    kind = action.get("kind")
    if kind == "click":
        width, height = pyautogui.size()
        x, y = action.get("x"), action.get("y")
        if not isinstance(x, int) or not isinstance(y, int) or not (0 <= x < width and 0 <= y < height):
            raise ValueError("Klikkpunktet er utenfor skjermen.")
        pyautogui.click(x=x, y=y)
        return f"Klikket på skjermposisjon {x}, {y}."
    if kind == "type":
        value = action.get("text")
        if not isinstance(value, str) or not value.strip() or len(value) > 500:
            raise ValueError("Teksten må være mellom 1 og 500 tegn.")
        pyautogui.write(value, interval=0.015)
        return f"Skrev {len(value)} tegn."
    if kind == "hotkey":
        keys = action.get("keys")
        if not isinstance(keys, list) or not 1 <= len(keys) <= 3:
            raise ValueError("Hurtigtasten må ha 1–3 taster.")
        normalized = [str(key).lower() for key in keys]
        if any(key not in ALLOWED_KEYS for key in normalized):
            raise ValueError("Hurtigtasten inneholder en tast som ikke er tillatt.")
        pyautogui.hotkey(*normalized)
        return "Utførte hurtigtast: " + " + ".join(normalized)
    raise ValueError("Denne PC-handlingen støttes ikke.")
