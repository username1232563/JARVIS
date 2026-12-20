"""Async client for a locally running Ollama server."""

import os
import httpx

from .database import get_setting, set_setting, list_memory_notes, is_skill_enabled

OLLAMA_URL = os.getenv("JARVIS_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
_DEFAULT_MODEL = os.getenv("JARVIS_OLLAMA_MODEL", "gpt-oss:20b")
_ACTIVE_MODEL = get_setting("active_model", _DEFAULT_MODEL)
SYSTEM_PROMPT = """Du er JARVIS, en hjelpsom personlig AI-assistent.
Svar tydelig og naturlig på norsk eller språket brukeren skriver.
Vær ærlig om hva du kan og ikke kan gjøre. Ikke påstå at du har utført handlinger
på PC-en eller på nettet hvis et godkjent verktøy ikke faktisk har gjort det.
Be om tydelig godkjenning før handlinger som sender meldinger, sletter filer,
installerer programvare, kjøper noe eller endrer kontoer."""


def get_active_model() -> str:
    return _ACTIVE_MODEL


def set_active_model(name: str) -> None:
    global _ACTIVE_MODEL
    _ACTIVE_MODEL = name
    set_setting("active_model", name)


async def generate_reply(message: str, history: list[dict] | None = None) -> str:
    """Send conversation context to the selected local Ollama model."""
    notes = list_memory_notes()[:30] if is_skill_enabled("memory_notes") else []
    memory_context = "\n".join("- " + item["content"] for item in reversed(notes))
    system_prompt = SYSTEM_PROMPT
    if memory_context:
        system_prompt += "\n\nBrukerens lagrede notater (bruk kun når relevant):\n" + memory_context
    messages = [{"role": "system", "content": system_prompt}]
    if history:
        messages.extend(history[-30:])
    messages.append({"role": "user", "content": message})

    timeout = httpx.Timeout(240.0, connect=5.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.post(
            f"{OLLAMA_URL}/api/chat",
            json={"model": _ACTIVE_MODEL, "messages": messages, "stream": False},
        )
        response.raise_for_status()
        payload = response.json()

    content = payload.get("message", {}).get("content")
    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("Ollama returnerte et tomt svar.")
    return content.strip()
