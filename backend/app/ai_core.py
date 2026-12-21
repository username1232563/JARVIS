"""JARVIS AI Core: route chat requests to local Ollama, Claude API, or Codex CLI.

Secrets are stored in the operating-system credential vault, never in SQLite or source.
Codex runs in a fresh temporary directory with a read-only sandbox for chat requests.
"""
import asyncio
import json
import os
import shutil
import subprocess
import tempfile
from typing import AsyncIterator

import httpx

from .database import get_setting, set_setting
from .ollama_client import OLLAMA_URL, get_active_model, set_active_model, get_http_client, generate_reply as ollama_reply, stream_reply as ollama_stream, JARVIS_MODEL_SYSTEM_PROMPT

SERVICE_NAME = "JARVIS"
VALID_PROVIDERS = {"ollama", "claude", "codex"}
DEFAULT_CLAUDE_MODEL = os.getenv("JARVIS_CLAUDE_MODEL", "claude-sonnet-4-5")
DEFAULT_CODEX_MODEL = os.getenv("JARVIS_CODEX_MODEL", "")
ANTHROPIC_VERSION = "2023-06-01"


def selected_provider() -> str:
    value = get_setting("ai_provider", "ollama")
    return value if value in VALID_PROVIDERS else "ollama"


def select_provider(provider: str) -> str:
    if provider not in VALID_PROVIDERS:
        raise ValueError("Ukjent AI-leverandør.")
    set_setting("ai_provider", provider)
    return provider


def _vault():
    try:
        import keyring
        return keyring
    except Exception as exc:
        raise RuntimeError("Windows Credential Manager er ikke tilgjengelig. Installer JARVIS på nytt eller kontroller nøkkellagringen.") from exc


def save_claude_key(api_key: str) -> None:
    value = api_key.strip()
    if not value or len(value) > 500 or any(ch.isspace() for ch in value):
        raise ValueError("API-nøkkelen ser ikke gyldig ut.")
    _vault().set_password(SERVICE_NAME, "claude_api_key", value)


def _claude_key() -> str | None:
    try:
        return _vault().get_password(SERVICE_NAME, "claude_api_key")
    except Exception:
        return None


def _codex_status() -> dict:
    executable = shutil.which("codex")
    if not executable:
        return {"available": False, "authenticated": False, "detail": "Codex CLI er ikke installert."}
    try:
        result = subprocess.run([executable, "login", "status"], capture_output=True, text=True, timeout=8, check=False, shell=False)
        authenticated = result.returncode == 0
        return {"available": True, "authenticated": authenticated,
                "detail": "Codex er logget inn." if authenticated else "Codex CLI er installert, men ikke logget inn."}
    except (OSError, subprocess.TimeoutExpired):
        return {"available": True, "authenticated": False, "detail": "Kunne ikke kontrollere Codex-innloggingen."}


async def provider_status() -> dict:
    ollama_connected = False
    ollama_models = []
    try:
        response = await get_http_client().get(f"{OLLAMA_URL}/api/tags", timeout=httpx.Timeout(4, connect=2))
        response.raise_for_status()
        ollama_connected = True
        ollama_models = [item.get("name") for item in response.json().get("models", []) if item.get("name")]
    except Exception:
        pass
    codex = await asyncio.to_thread(_codex_status)
    return {
        "selected": selected_provider(),
        "providers": [
            {"id":"ollama","name":"Ollama","available":ollama_connected,"configured":ollama_connected,
             "detail":f"Lokal modellmotor · {len(ollama_models)} modeller funnet","models":ollama_models},
            {"id":"claude","name":"Claude","available":bool(_claude_key()),"configured":bool(_claude_key()),
             "detail":"Claude API-nøkkel lagret i Windows Credential Manager." if _claude_key() else "Krever Claude Console API-nøkkel."},
            {"id":"codex","name":"ChatGPT Codex","available":codex["available"],"configured":codex["authenticated"],"detail":codex["detail"]},
        ],
    }


def _messages_text(message: str, history: list[dict] | None) -> list[dict]:
    safe = []
    for item in (history or [])[-12:]:
        if isinstance(item, dict) and item.get("role") in {"user","assistant"} and isinstance(item.get("content"),str):
            safe.append({"role":item["role"],"content":item["content"][-5000:]})
    safe.append({"role":"user","content":message[:6000]})
    return safe


async def _claude_reply(message: str, history: list[dict] | None, model: str | None) -> str:
    key = _claude_key()
    if not key:
        raise RuntimeError("Claude er ikke koblet til. Legg inn en Claude API-nøkkel i AI Core.")
    messages = _messages_text(message, history)
    response = await get_http_client().post(
        "https://api.anthropic.com/v1/messages",
        headers={"x-api-key":key,"anthropic-version":ANTHROPIC_VERSION,"content-type":"application/json"},
        json={"model":(model or DEFAULT_CLAUDE_MODEL)[:120],"max_tokens":1800,"system":"Du er JARVIS, en hjelpsom personlig AI-assistent. Svar tydelig på norsk eller språket brukeren bruker. Ikke påstå at du har utført PC-handlinger uten et godkjent JARVIS-verktøy.","messages":messages},
        timeout=httpx.Timeout(90, connect=10),
    )
    response.raise_for_status()
    blocks = response.json().get("content",[])
    text = "\n".join(block.get("text","") for block in blocks if block.get("type") == "text").strip()
    if not text:
        raise RuntimeError("Claude returnerte et tomt svar.")
    return text


def _codex_reply_sync(message: str, history: list[dict] | None, model: str | None) -> str:
    executable = shutil.which("codex")
    if not executable:
        raise RuntimeError("Codex CLI er ikke installert på denne PC-en.")
    try:
        status = subprocess.run([executable,"login","status"],capture_output=True,text=True,timeout=8,check=False,shell=False)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Kontroll av Codex-innlogging tok for lang tid.") from exc
    if status.returncode != 0:
        raise RuntimeError("Codex er ikke logget inn. Logg inn i Codex CLI først.")
    transcript = []
    for item in (history or [])[-10:]:
        if isinstance(item,dict) and item.get("role") in {"user","assistant"} and isinstance(item.get("content"),str):
            transcript.append(("Bruker" if item["role"]=="user" else "JARVIS")+": "+item["content"][-2500:])
    prompt = "Du er JARVIS sin samtalemodell. Svar tydelig på norsk eller brukerens språk. Du skal bare svare med tekst og ikke utføre kommandoer, endre filer eller bruke eksterne verktøy. Ikke påstå at du har utført handlinger.\n\n"
    if transcript:
        prompt += "Samtalehistorikk:\n"+"\n".join(transcript)+"\n\n"
    prompt += "Bruker: "+message[:6000]
    with tempfile.TemporaryDirectory(prefix="jarvis-codex-chat-") as workdir:
        args=[executable,"exec","--json","--ephemeral","--sandbox","read-only","--skip-git-repo-check"]
        if model:
            args.extend(["--model",model[:120]])
        args.append(prompt)
        try:
            result=subprocess.run(args,cwd=workdir,capture_output=True,text=True,timeout=180,check=False,shell=False)
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("Codex brukte for lang tid på å svare.") from exc
    if result.returncode != 0:
        detail=(result.stderr or result.stdout or "Codex kunne ikke fullføre oppgaven.")[-700:]
        raise RuntimeError("Codex-feil: "+detail)
    answer=[]
    for line in result.stdout.splitlines():
        try:
            event=json.loads(line)
        except json.JSONDecodeError:
            continue
        item=event.get("item",{})
        if event.get("type") == "item.completed" and item.get("type") == "agent_message" and isinstance(item.get("text"),str):
            answer.append(item["text"])
    text="\n".join(answer).strip()
    if not text:
        raise RuntimeError("Codex returnerte ikke et lesbart svar.")
    return text


JARVIS_MODEL_NAME = "jarvis-assistant:latest"


async def create_jarvis_model(base_model: str | None = None) -> dict:
    """Create the named JARVIS Ollama model from an already-installed base model."""
    base = (base_model or get_active_model()).strip()
    if not base or len(base) > 120 or any(ch.isspace() for ch in base):
        raise ValueError("Ugyldig grunnmodell.")
    if base.split(":")[0] == "jarvis-assistant":
        raise ValueError("Velg en annen grunnmodell enn JARVIS-modellen.")
    response = await get_http_client().post(
        f"{OLLAMA_URL}/api/create",
        json={
            "model": JARVIS_MODEL_NAME,
            "from": base,
            "system": JARVIS_MODEL_SYSTEM_PROMPT,
            "parameters": {"temperature": 0.25, "num_ctx": 8192},
            "messages": [
                {"role": "user", "content": "Hva gjør du når jeg ber deg utføre en handling på PC-en?"},
                {"role": "assistant", "content": "Jeg lager en konkret plan gjennom JARVIS sine godkjente verktøy. Jeg utfører ikke handlinger uten nødvendige tillatelser og godkjenning."},
                {"role": "user", "content": "Kan du si at du har slettet en fil hvis du bare har foreslått det?"},
                {"role": "assistant", "content": "Nei. Jeg rapporterer bare handlinger som et JARVIS-verktøy faktisk har fullført."},
            ],
            "stream": False,
        },
        timeout=httpx.Timeout(900.0, connect=5.0),
    )
    response.raise_for_status()
    set_setting("jarvis_base_model", base)
    set_active_model(JARVIS_MODEL_NAME)
    return {"name": JARVIS_MODEL_NAME, "base_model": base, "status": "created", "active": True}


async def jarvis_model_status() -> dict:
    response = await get_http_client().get(f"{OLLAMA_URL}/api/tags", timeout=httpx.Timeout(15, connect=3))
    response.raise_for_status()
    models = [item.get("name", "") for item in response.json().get("models", [])]
    installed = any(name == JARVIS_MODEL_NAME or name.startswith("jarvis-assistant:") for name in models)
    return {"name": JARVIS_MODEL_NAME, "installed": installed, "active": get_active_model() == JARVIS_MODEL_NAME, "base_model": get_setting("jarvis_base_model", "") if installed else None}


async def generate_reply(message: str, history: list[dict] | None = None, provider: str | None = None, model: str | None = None) -> str:
    selected = provider or selected_provider()
    if selected not in VALID_PROVIDERS:
        raise ValueError("Ukjent AI-leverandør.")
    if selected == "ollama":
        return await ollama_reply(message, history)
    if selected == "claude":
        return await _claude_reply(message, history, model)
    return await asyncio.to_thread(_codex_reply_sync, message, history, model)


async def stream_reply(message: str, history: list[dict] | None = None, provider: str | None = None, model: str | None = None) -> AsyncIterator[str]:
    selected = provider or selected_provider()
    if selected == "ollama":
        async for token in ollama_stream(message, history):
            yield token
        return
    # Cloud providers currently return a complete answer; the UI still receives it through the same stream contract.
    yield await generate_reply(message, history, selected, model)


async def generate_planning_reply(system_prompt: str, user_prompt: str, provider: str | None = None, model: str | None = None) -> str:
    """Generate structured planner text through the currently selected provider."""
    selected = provider or selected_provider()
    if selected == "ollama":
        response = await get_http_client().post(
            f"{OLLAMA_URL}/api/chat",
            json={"model":get_active_model(),"stream":False,"format":"json","keep_alive":"10m",
                  "messages":[{"role":"system","content":system_prompt},{"role":"user","content":user_prompt}]},
            timeout=180,
        )
        response.raise_for_status()
        result = response.json().get("message",{}).get("content","")
        if not isinstance(result,str) or not result.strip():
            raise RuntimeError("Ollama returnerte ingen plan.")
        return result.strip()
    if selected == "claude":
        key = _claude_key()
        if not key:
            raise RuntimeError("Claude er ikke koblet til. Legg inn en Claude API-nøkkel i AI Core.")
        response = await get_http_client().post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key":key,"anthropic-version":ANTHROPIC_VERSION,"content-type":"application/json"},
            json={"model":(model or DEFAULT_CLAUDE_MODEL)[:120],"max_tokens":1800,"system":system_prompt,
                  "messages":[{"role":"user","content":user_prompt[:6000]}]},
            timeout=httpx.Timeout(90,connect=10),
        )
        response.raise_for_status()
        blocks=response.json().get("content",[])
        result="\\n".join(block.get("text","") for block in blocks if block.get("type")=="text").strip()
        if not result:
            raise RuntimeError("Claude returnerte ingen plan.")
        return result
    return await asyncio.to_thread(_codex_reply_sync, system_prompt+"\\n\\n"+user_prompt, [], model)
