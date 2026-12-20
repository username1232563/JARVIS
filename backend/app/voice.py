"""Local Windows text-to-speech adapter for JARVIS."""
import platform


def voice_status() -> dict:
    if platform.system() != "Windows":
        return {"available": False, "engine": "windows-sapi", "reason": "Windows tale er bare tilgjengelig på Windows."}
    try:
        import pyttsx3  # noqa: F401
    except ImportError:
        return {"available": False, "engine": "windows-sapi", "reason": "Installer JARVIS med taleavhengighetene for å aktivere stemme."}
    return {"available": True, "engine": "windows-sapi", "reason": None}


def speak_text(text: str) -> None:
    """Speak text locally; audio is not uploaded or saved."""
    if platform.system() != "Windows":
        raise RuntimeError("Lokal Windows-tale er bare tilgjengelig på Windows.")
    try:
        import pyttsx3
    except ImportError as exc:
        raise RuntimeError("Tale er ikke installert. Installer pyttsx3 på Windows.") from exc
    engine = pyttsx3.init("sapi5")
    engine.setProperty("rate", 185)
    engine.say(text)
    engine.runAndWait()
    engine.stop()
