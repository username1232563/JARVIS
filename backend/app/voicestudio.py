"""Optional local VoiceStudio bridge for JARVIS voice output.

VoiceStudio remains a separately installed application. JARVIS talks to its
loopback OpenAI-compatible API and never downloads or bundles VoiceStudio.
"""
import httpx

from .database import get_setting, set_setting

DEFAULT_URL = "http://127.0.0.1:3900"


def get_profile_id() -> str:
    return get_setting("voicestudio_profile_id", "").strip()


def save_profile_id(profile_id: str) -> None:
    profile_id = profile_id.strip()
    if len(profile_id) > 200:
        raise ValueError("Voice profile-ID-en er for lang.")
    set_setting("voicestudio_profile_id", profile_id)


def set_enabled(enabled: bool) -> None:
    set_setting("voicestudio_enabled", "1" if enabled else "0")


def is_enabled() -> bool:
    return get_setting("voicestudio_enabled", "0") == "1"


def status() -> dict:
    try:
        with httpx.Client(timeout=httpx.Timeout(3.0, connect=1.0), trust_env=False) as client:
            response = client.get(f"{DEFAULT_URL}/v1/models")
            response.raise_for_status()
            data = response.json()
        return {
            "available": True,
            "url": DEFAULT_URL,
            "profile_id": get_profile_id(),
            "enabled": is_enabled(),
            "models": len(data.get("data", [])) if isinstance(data, dict) else 0,
        }
    except (httpx.HTTPError, ValueError):
        return {
            "available": False,
            "url": DEFAULT_URL,
            "profile_id": get_profile_id(),
            "enabled": is_enabled(),
            "models": 0,
        }


def synthesize(text: str) -> bytes:
    profile_id = get_profile_id()
    if not profile_id:
        raise ValueError("Legg inn VoiceStudio-profil-ID etter at du har lagret en stemme i VoiceStudio.")
    payload = {
        "model": "tts-1",
        "input": text[:2500],
        "voice": profile_id,
        "response_format": "wav",
    }
    try:
        with httpx.Client(timeout=httpx.Timeout(120.0, connect=2.0), trust_env=False) as client:
            response = client.post(f"{DEFAULT_URL}/v1/audio/speech", json=payload)
            response.raise_for_status()
            if not response.content:
                raise RuntimeError("VoiceStudio returnerte ingen lyd.")
            return response.content
    except httpx.HTTPStatusError as exc:
        detail = exc.response.text[:300]
        raise RuntimeError(f"VoiceStudio-feil ({exc.response.status_code}): {detail}") from exc
    except httpx.HTTPError as exc:
        raise RuntimeError("Får ikke kontakt med VoiceStudio på denne PC-en. Start VoiceStudio og prøv igjen.") from exc
