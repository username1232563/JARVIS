"""Local Windows text-to-speech adapter for JARVIS."""
import platform

from .database import get_setting, set_setting


def _engine():
    if platform.system() != "Windows":
        raise RuntimeError("Lokal Windows-tale er bare tilgjengelig på Windows.")
    try:
        import pyttsx3
    except ImportError as exc:
        raise RuntimeError("Tale er ikke installert. Installer pyttsx3 på Windows.") from exc
    return pyttsx3.init("sapi5")


def voice_status() -> dict:
    if platform.system() != "Windows":
        return {"available": False, "engine": "windows-sapi", "reason": "Windows tale er bare tilgjengelig på Windows."}
    try:
        engine = _engine()
        voices = engine.getProperty("voices") or []
        engine.stop()
        return {"available": True, "engine": "windows-sapi", "reason": None, "voice_count": len(voices)}
    except (ImportError, RuntimeError, OSError) as exc:
        return {"available": False, "engine": "windows-sapi", "reason": str(exc)}


def list_voices() -> list[dict]:
    engine = _engine()
    try:
        return [
            {"id": str(voice.id), "name": str(voice.name),
             "language": str(voice.languages[0]) if getattr(voice, "languages", None) else ""}
            for voice in (engine.getProperty("voices") or [])
        ]
    finally:
        engine.stop()


def set_voice(voice_id: str) -> None:
    available = {voice["id"] for voice in list_voices()}
    if voice_id not in available:
        raise ValueError("Ugyldig stemmevalg.")
    set_setting("voice_id", voice_id)


def speak_text(text: str, voice_id: str | None = None) -> None:
    """Speak text locally; audio is not uploaded or saved."""
    engine = _engine()
    try:
        selected = voice_id or get_setting("voice_id", "")
        if selected:
            available = {str(voice.id) for voice in (engine.getProperty("voices") or [])}
            if selected not in available:
                raise ValueError("Den valgte stemmen finnes ikke på denne PC-en.")
            engine.setProperty("voice", selected)
        engine.setProperty("rate", 185)
        engine.say(text)
        engine.runAndWait()
    finally:
        engine.stop()
