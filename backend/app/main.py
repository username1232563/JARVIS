"""FastAPI entry point for JARVIS."""

import json
import re
from contextlib import asynccontextmanager
from typing import AsyncIterator

import httpx
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, Response
from pydantic import BaseModel, Field

from .ollama_client import OLLAMA_URL, generate_reply, stream_reply, get_active_model, set_active_model, get_http_client, close_http_client
from .database import (add_memory_note, delete_memory_note, initialize, list_memory_notes, create_task, list_tasks, approve_task, cancel_task, list_skills, set_skill_enabled, is_skill_enabled, list_audit_events, get_setting)
from .workspace import list_text_files, read_text_file, search_text_files
from .voice import voice_status, speak_text, list_voices, set_voice
from . import voicestudio, pc_control, agent_engine, scheduler, social_drafts, ai_core
from .permissions import list_permissions, set_grant, is_granted
from .speech_to_text import speech_status, transcribe_audio_file
from .voice_commands import parse_local_action
from .system_status import get_system_status
from .app_launcher import list_approved_apps, list_approved_folders
from .memory_v2 import list_notes as list_memory_v2, search_notes as search_memory_v2, update_metadata as update_memory_metadata
from pathlib import Path
import asyncio
import tempfile

@asynccontextmanager
async def lifespan(_app: FastAPI):
    initialize()
    scheduler.initialize_scheduler()
    social_drafts.initialize_social()
    worker = asyncio.create_task(_scheduler_worker())
    yield
    worker.cancel()
    try:
        await worker
    except asyncio.CancelledError:
        pass
    await close_http_client()


async def _scheduler_worker():
    while True:
        try:
            await asyncio.to_thread(scheduler.queue_due_schedules)
        except Exception:
            pass
        await asyncio.sleep(10)


app = FastAPI(title="JARVIS API", version="0.4.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "jarvis://app"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type"],
)

initialize()

MODEL_PATTERN = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._:/-]{0,119}$")


class ChatMessage(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str = Field(min_length=1, max_length=6000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=6000)
    history: list[ChatMessage] = Field(default_factory=list, max_length=24)
    provider: str | None = Field(default=None, pattern="^(ollama|claude|codex)$")
    model: str | None = Field(default=None, max_length=120)


class ChatResponse(BaseModel):
    reply: str
    model: str


class PullRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class JarvisModelBuildRequest(BaseModel):
    base_model: str | None = Field(default=None, max_length=120)


class AIProviderSelectionRequest(BaseModel):
    provider: str = Field(pattern="^(ollama|claude|codex)$")


class ClaudeCredentialRequest(BaseModel):
    api_key: str = Field(min_length=10, max_length=500)


async def ollama_json(path: str) -> dict:
    try:
        client = get_http_client()
        response = await client.get(f"{OLLAMA_URL}{path}", timeout=httpx.Timeout(15, connect=3))
        response.raise_for_status()
        return response.json()
    except httpx.ConnectError as exc:
        raise HTTPException(status_code=503, detail="Ollama kjører ikke. Start Ollama og prøv igjen.") from exc
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail=f"Ollama svarte med HTTP {exc.response.status_code}.") from exc


class SpeakRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2500)
    voice_id: str | None = Field(default=None, max_length=500)


class VoiceSelectionRequest(BaseModel):
    voice_id: str = Field(min_length=1, max_length=500)


class MemoryMetadataRequest(BaseModel):
    tags: list[str] = Field(default_factory=list, max_length=10)
    pinned: bool = False


class PermissionRequest(BaseModel):
    enabled: bool


class AgentPlanRequest(BaseModel):
    goal: str = Field(min_length=1, max_length=2000)


class ScheduleRequest(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    task_type: str = Field(min_length=1, max_length=40)
    payload: dict = Field(default_factory=dict)
    run_at: str = Field(min_length=10, max_length=50)
    repeat_rule: str = Field(default="none", pattern="^(none|daily|weekly)$")


class SocialDraftRequest(BaseModel):
    platform: str = Field(pattern="^(tiktok|youtube_shorts|instagram_reels)$")
    video_path: str = Field(min_length=1, max_length=1000)
    caption: str = Field(min_length=1, max_length=2200)
    hashtags: str = Field(default="", max_length=1000)


class PCActionRequest(BaseModel):
    kind: str = Field(pattern="^(click|type|hotkey)$")
    x: int | None = Field(default=None, ge=0, le=20000)
    y: int | None = Field(default=None, ge=0, le=20000)
    text: str = Field(default="", max_length=500)
    keys: list[str] = Field(default_factory=list, max_length=3)


class VoiceStudioSettingsRequest(BaseModel):
    profile_id: str = Field(default="", max_length=200)
    enabled: bool = False


@app.get("/api/voice/voicestudio/status")
async def get_voicestudio_status() -> dict:
    return await asyncio.to_thread(voicestudio.status)


@app.post("/api/voice/voicestudio/settings")
async def save_voicestudio_settings(request: VoiceStudioSettingsRequest) -> dict:
    try:
        await asyncio.to_thread(voicestudio.save_profile_id, request.profile_id)
        await asyncio.to_thread(voicestudio.set_enabled, request.enabled)
        return {"status": "saved", "profile_id": request.profile_id.strip(), "enabled": request.enabled}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/voice/voicestudio/speak")
async def speak_with_voicestudio(request: SpeakRequest):
    if not voicestudio.is_enabled():
        raise HTTPException(status_code=409, detail="VoiceStudio-stemme er ikke aktivert i JARVIS.")
    text = request.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Teksten kan ikke være tom.")
    try:
        audio = await asyncio.to_thread(voicestudio.synthesize, text)
        from fastapi.responses import Response
        return Response(content=audio, media_type="audio/wav", headers={"Cache-Control": "no-store"})
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/voice/status")
async def get_voice_status() -> dict:
    return voice_status()


@app.get("/api/voice/input/status")
async def get_voice_input_status() -> dict:
    return speech_status()


@app.post("/api/voice/transcribe")
async def transcribe_voice(file: UploadFile = File(...)) -> dict:
    content_type = (file.content_type or "").lower().split(";")[0].strip()
    suffixes = {
        "audio/webm": ".webm",
        "audio/ogg": ".ogg",
        "audio/wav": ".wav",
        "audio/x-wav": ".wav",
        "audio/mp4": ".mp4",
        "audio/mpeg": ".mp3",
    }
    if content_type not in suffixes:
        raise HTTPException(status_code=415, detail="Lydformatet støttes ikke. Bruk WebM, OGG, WAV eller MP4-lyd.")
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(prefix="jarvis-audio-", suffix=suffixes[content_type], delete=False) as temp:
            temp_path = temp.name
            total = 0
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > 15 * 1024 * 1024:
                    raise HTTPException(status_code=413, detail="Lydklippet er for stort. Maksgrensen er 15 MB.")
                temp.write(chunk)
        if total == 0:
            raise HTTPException(status_code=400, detail="Lydklippet er tomt.")
        result = await asyncio.to_thread(transcribe_audio_file, temp_path)
        if not result.get("text", "").strip():
            raise HTTPException(status_code=422, detail="Jeg fant ingen tydelig tale i lydklippet.")
        return result
    except HTTPException:
        raise
    except (RuntimeError, OSError, ValueError) as exc:
        raise HTTPException(status_code=503, detail="Lokal talegjenkjenning feilet: " + str(exc)[:300]) from exc
    finally:
        await file.close()
        if temp_path:
            try:
                Path(temp_path).unlink(missing_ok=True)
            except OSError:
                pass


@app.get("/api/voice/voices")
async def get_voice_options() -> dict:
    try:
        return {"voices": await asyncio.to_thread(list_voices), "selected_voice": get_setting("voice_id", "")}
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post("/api/voice/selection")
async def choose_voice(request: VoiceSelectionRequest) -> dict:
    try:
        await asyncio.to_thread(set_voice, request.voice_id)
        return {"voice_id": request.voice_id, "status": "saved"}
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/voice/speak")
async def speak(request: SpeakRequest) -> dict:
    text = request.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Teksten kan ikke være tom.")
    try:
        if request.voice_id:
            await asyncio.to_thread(speak_text, text, request.voice_id)
        else:
            await asyncio.to_thread(speak_text, text)
        return {"status": "spoken", "characters": len(text)}
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/system/status")
async def system_status() -> dict:
    if not is_skill_enabled("pc_status"):
        raise HTTPException(status_code=403, detail="Ferdigheten PC-oversikt er deaktivert.")
    return await asyncio.to_thread(get_system_status)


@app.get("/api/ai/providers")
async def get_ai_providers() -> dict:
    return await ai_core.provider_status()


@app.post("/api/ai/providers/select")
async def choose_ai_provider(request: AIProviderSelectionRequest) -> dict:
    try:
        provider = ai_core.select_provider(request.provider)
        return {"selected":provider}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.put("/api/ai/providers/claude-key")
async def save_claude_credential(request: ClaudeCredentialRequest) -> dict:
    try:
        await asyncio.to_thread(ai_core.save_claude_key, request.api_key)
        return {"saved":True,"message":"Claude-nøkkelen er lagret i Windows Credential Manager."}
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/ai/providers/claude-key")
async def delete_claude_credential() -> dict:
    try:
        await asyncio.to_thread(ai_core._vault().delete_password, ai_core.SERVICE_NAME, "claude_api_key")
        return {"deleted":True}
    except Exception:
        raise HTTPException(status_code=404, detail="Fant ingen lagret Claude-nøkkel.")


@app.get("/api/health")
async def health() -> dict:
    try:
        data = await ollama_json("/api/tags")
        return {"status": "ok", "name": "JARVIS", "model": get_active_model(), "ollama": "connected", "installed_models": len(data.get("models", []))}
    except HTTPException:
        return {"status": "degraded", "name": "JARVIS", "model": get_active_model(), "ollama": "offline", "installed_models": 0}


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Meldingen kan ikke være tom.")
    try:
        history = [{"role": item.role, "content": item.content} for item in request.history]
        provider = request.provider or ai_core.selected_provider()
        reply = await ai_core.generate_reply(request.message.strip(), history, provider, request.model)
        return ChatResponse(reply=reply, model=provider + (":" + request.model if request.model else ""))
    except httpx.ConnectError as exc:
        raise HTTPException(status_code=503, detail=f"Kan ikke koble til Ollama på {OLLAMA_URL}.") from exc
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail=f"Ollama svarte med HTTP {exc.response.status_code}.") from exc
    except (httpx.TimeoutException, RuntimeError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc



@app.post("/api/chat/stream")
async def chat_stream(request: ChatRequest) -> StreamingResponse:
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Meldingen kan ikke være tom.")
    history = [{"role": item.role, "content": item.content} for item in request.history]
    action = parse_local_action(request.message)
    proposed_task = None
    action_reply = None
    if action:
        if not is_skill_enabled("app_launcher"):
            action_reply = "Appstarter er deaktivert. Aktiver ferdigheten under Utvidelser før du ber meg åpne programmer eller mapper."
        else:
            proposed_task = create_task(
                action["task_type"],
                action["title"],
                json.dumps(action["payload"], ensure_ascii=False),
            )
            action_reply = action["title"] + " er lagt i oppgaver. Jeg åpner det først når du godkjenner."

    async def events() -> AsyncIterator[str]:
        if action_reply:
            yield json.dumps({"token": action_reply}, ensure_ascii=False) + "\n"
            if proposed_task:
                yield json.dumps({"task": proposed_task}, ensure_ascii=False) + "\n"
            yield json.dumps({"done": True}) + "\n"
            return
        try:
            async for token in ai_core.stream_reply(request.message.strip(), history, request.provider, request.model):
                yield json.dumps({"token": token}, ensure_ascii=False) + "\n"
            yield json.dumps({"done": True}) + "\n"
        except httpx.ConnectError:
            yield json.dumps({"error": "Kan ikke koble til Ollama. Kontroller at Ollama kjører."}, ensure_ascii=False) + "\n"
        except httpx.HTTPStatusError as exc:
            yield json.dumps({"error": "Ollama svarte med HTTP-feil."}, ensure_ascii=False) + "\n"
        except (httpx.TimeoutException, httpx.HTTPError, RuntimeError, ValueError) as exc:
            yield json.dumps({"error": str(exc) or "Strømmingen ble avbrutt."}, ensure_ascii=False) + "\n"

    return StreamingResponse(
        events(),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )




@app.get("/api/models/jarvis/status")
async def get_jarvis_model_status() -> dict:
    try:
        return await ai_core.jarvis_model_status()
    except httpx.ConnectError as exc:
        raise HTTPException(status_code=503, detail="Ollama kjører ikke.") from exc
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail="Kunne ikke hente JARVIS-modellstatus.") from exc


@app.post("/api/models/jarvis/create")
async def build_jarvis_model(request: JarvisModelBuildRequest) -> dict:
    try:
        return await ai_core.create_jarvis_model(request.base_model)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except httpx.ConnectError as exc:
        raise HTTPException(status_code=503, detail="Ollama kjører ikke. Start Ollama og prøv igjen.") from exc
    except httpx.HTTPStatusError as exc:
        detail = "Ollama kunne ikke bygge JARVIS-modellen."
        try:
            detail = exc.response.json().get("error", detail)
        except Exception:
            pass
        raise HTTPException(status_code=502, detail=detail[:400]) from exc
    except httpx.TimeoutException as exc:
        raise HTTPException(status_code=504, detail="Byggingen tok for lang tid. Kontroller Ollama og prøv igjen.") from exc


@app.get("/api/models")
async def list_models() -> dict:
    data = await ollama_json("/api/tags")
    return {"models": data.get("models", []), "active_model": get_active_model()}


@app.post("/api/models/active")
async def choose_model(request: PullRequest) -> dict:
    name = request.name.strip()
    if not MODEL_PATTERN.fullmatch(name):
        raise HTTPException(status_code=400, detail="Ugyldig modellnavn.")
    data = await ollama_json("/api/tags")
    installed = {item.get("name") for item in data.get("models", [])}
    if name not in installed:
        raise HTTPException(status_code=404, detail="Modellen er ikke installert.")
    set_active_model(name)
    return {"active_model": name}


@app.post("/api/models/pull")
async def pull_model(request: PullRequest) -> StreamingResponse:
    name = request.name.strip()
    if not MODEL_PATTERN.fullmatch(name):
        raise HTTPException(status_code=400, detail="Ugyldig modellnavn.")

    async def events() -> AsyncIterator[str]:
        timeout = httpx.Timeout(None, connect=5)
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                async with client.stream("POST", f"{OLLAMA_URL}/api/pull", json={"name": name, "stream": True}) as response:
                    if response.status_code >= 400:
                        yield json.dumps({"error": f"Ollama-feil: HTTP {response.status_code}"}) + "\n"
                        return
                    async for line in response.aiter_lines():
                        if line:
                            yield line + "\n"
        except httpx.ConnectError:
            yield json.dumps({"error": "Kunne ikke koble til Ollama."}) + "\n"
        except httpx.HTTPError as exc:
            yield json.dumps({"error": f"Nedlastingsfeil: {str(exc)}"}) + "\n"

    return StreamingResponse(events(), media_type="application/x-ndjson")


@app.delete("/api/models/{model_name:path}")
async def delete_model(model_name: str) -> dict:
    if not MODEL_PATTERN.fullmatch(model_name):
        raise HTTPException(status_code=400, detail="Ugyldig modellnavn.")
    if model_name == get_active_model():
        raise HTTPException(status_code=409, detail="Velg en annen aktiv modell før du sletter denne.")
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.request("DELETE", f"{OLLAMA_URL}/api/delete", json={"name": model_name})
            response.raise_for_status()
        return {"status": "deleted", "name": model_name}
    except httpx.ConnectError as exc:
        raise HTTPException(status_code=503, detail="Ollama kjører ikke.") from exc
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=400, detail=f"Kunne ikke slette modellen (HTTP {exc.response.status_code}).") from exc

class TaskCreateRequest(BaseModel):
    task_type: str = Field(pattern="^(save_memory_note|create_workspace_file|launch_app|open_folder|pc_click|pc_type|pc_hotkey|browser_open_url)$")
    content: str = Field(default="", max_length=100000)
    filename: str | None = Field(default=None, max_length=84)
    app_id: str | None = Field(default=None, max_length=32)
    folder_id: str | None = Field(default=None, max_length=32)


class MemoryNoteRequest(BaseModel):
    content: str = Field(min_length=1, max_length=2000)


@app.get("/api/memory")
async def get_memory() -> dict:
    if not is_skill_enabled("memory_notes"):
        raise HTTPException(status_code=403, detail="Ferdigheten Hukommelse er deaktivert.")
    return {"notes": list_memory_v2()}


@app.post("/api/memory")
async def create_memory(request: MemoryNoteRequest) -> dict:
    if not is_skill_enabled("memory_notes"):
        raise HTTPException(status_code=403, detail="Ferdigheten Hukommelse er deaktivert.")
    content = request.content.strip()
    if not content:
        raise HTTPException(status_code=400, detail="Notatet kan ikke være tomt.")
    return {"note": add_memory_note(content)}


@app.delete("/api/memory/{note_id}")
async def remove_memory(note_id: int) -> dict:
    if not is_skill_enabled("memory_notes"):
        raise HTTPException(status_code=403, detail="Ferdigheten Hukommelse er deaktivert.")
    if note_id < 1 or not delete_memory_note(note_id):
        raise HTTPException(status_code=404, detail="Fant ikke notatet.")
    return {"status": "deleted", "id": note_id}



@app.get("/api/memory/search")
async def search_memory(q: str = "") -> dict:
    if not is_skill_enabled("memory_notes"):
        raise HTTPException(status_code=403, detail="Ferdigheten Hukommelse er deaktivert.")
    try:
        return {"notes": search_memory_v2(q), "query": q.strip()}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/memory/{note_id}/metadata")
async def update_memory_note_metadata(note_id: int, request: MemoryMetadataRequest) -> dict:
    if not is_skill_enabled("memory_notes"):
        raise HTTPException(status_code=403, detail="Ferdigheten Hukommelse er deaktivert.")
    try:
        note = update_memory_metadata(note_id, request.tags, request.pinned)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if note is None:
        raise HTTPException(status_code=404, detail="Fant ikke notatet.")
    return {"note": note}


@app.get("/api/extensions/catalog")
async def get_extension_catalog() -> dict:
    catalog_path = Path(__file__).resolve().parents[2] / "extensions" / "catalog.json"
    try:
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=503, detail="Utvidelseskatalogen er ikke tilgjengelig.") from exc
    return {"extensions": catalog.get("extensions", []), "policy": catalog.get("policy", {})}


@app.get("/api/models/runtime")
async def model_runtime() -> dict:
    data = await ollama_json("/api/ps")
    return {"running": data.get("models", []), "active_model": get_active_model()}

@app.get("/api/folders")
async def get_approved_folders() -> dict:
    if not is_skill_enabled("app_launcher"):
        raise HTTPException(status_code=403, detail="Ferdigheten Appstarter er deaktivert.")
    return {"folders": await asyncio.to_thread(list_approved_folders)}


@app.get("/api/apps")
async def get_approved_apps() -> dict:
    if not is_skill_enabled("app_launcher"):
        raise HTTPException(status_code=403, detail="Ferdigheten Appstarter er deaktivert.")
    return {"apps": await asyncio.to_thread(list_approved_apps)}


@app.get("/api/permissions")
async def get_permissions() -> dict:
    return {"permissions": list_permissions()}


@app.post("/api/permissions/{permission_id}")
async def update_permission(permission_id: str, request: PermissionRequest) -> dict:
    try:
        permission = set_grant(permission_id, request.enabled)
        return {"permission": permission}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/pc-control/status")
async def get_pc_control_status() -> dict:
    return await asyncio.to_thread(pc_control.status)


@app.get("/api/screen/capture")
async def capture_screen():
    if not is_granted("screen_read"):
        raise HTTPException(status_code=403, detail="Godkjenn Skjermlesing i kontrollsenteret først.")
    try:
        import io
        import pyautogui
        image = await asyncio.to_thread(pyautogui.screenshot)
        output = io.BytesIO()
        image.save(output, format="PNG")
        return Response(content=output.getvalue(), media_type="image/png", headers={"Cache-Control":"no-store"})
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Kunne ikke hente skjermbildet: " + str(exc)[:200]) from exc


@app.post("/api/screen/analyze")
async def analyze_screen() -> dict:
    if not is_granted("screen_read"):
        raise HTTPException(status_code=403, detail="Godkjenn Skjermlesing i kontrollsenteret først.")
    try:
        import base64
        import io
        import pyautogui
        image = await asyncio.to_thread(pyautogui.screenshot)
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=75)
        encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
        client = get_http_client()
        model_info = await client.post(f"{OLLAMA_URL}/api/show", json={"model":get_active_model()}, timeout=20)
        model_info.raise_for_status()
        capabilities = model_info.json().get("capabilities", [])
        if "vision" not in capabilities:
            raise HTTPException(status_code=409, detail="Aktiv modell støtter ikke bilder. Installer og velg en Ollama-visjonsmodell for skjermforståelse.")
        response = await client.post(f"{OLLAMA_URL}/api/chat", json={
            "model":get_active_model(),"stream":False,"keep_alive":"10m",
            "messages":[{"role":"user","content":"Beskriv kort hva som vises på skjermen. Identifiser åpne programmer, synlige knapper og dialoger. Ikke utfør handlinger eller gjett skjult innhold.","images":[encoded]}]
        }, timeout=120)
        response.raise_for_status()
        description = response.json().get("message",{}).get("content","").strip()
        if not description:
            raise RuntimeError("Modellen returnerte ingen skjermbeskrivelse.")
        return {"description":description,"model":get_active_model()}
    except HTTPException:
        raise
    except httpx.ConnectError as exc:
        raise HTTPException(status_code=503, detail="Ollama er ikke tilgjengelig.") from exc
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail="Skjermanalysen feilet. Kontroller at modellen støtter bilder.") from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Kunne ikke analysere skjermen: " + str(exc)[:200]) from exc


@app.post("/api/agent/plan")
async def create_agent_plan(request: AgentPlanRequest) -> dict:
    try:
        return await agent_engine.create_plan(request.goal)
    except httpx.ConnectError as exc:
        raise HTTPException(status_code=503, detail="Ollama kjører ikke. Start Ollama og prøv igjen.") from exc
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail="AI-modellen kunne ikke lage en plan.") from exc
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/schedules")
async def get_schedules() -> dict:
    return {"schedules": await asyncio.to_thread(scheduler.list_schedules)}


@app.post("/api/schedules")
async def add_schedule(request: ScheduleRequest) -> dict:
    try:
        step = {"type": request.task_type, **request.payload}
        task_type, title, payload = agent_engine._validate(step)
        if task_type.startswith("pc_") and (not is_granted("pc_control") or pc_control.status()["stopped"]):
            raise PermissionError("Godkjenn og start PC-kontroll før du planlegger PC-handlinger.")
        if task_type == "browser_open_url" and not is_granted("browser_control"):
            raise PermissionError("Godkjenn Nettleser før du planlegger nettleserhandlinger.")
        if task_type in {"launch_app","open_folder"} and not is_skill_enabled("app_launcher"):
            raise PermissionError("Aktiver Appstarter før du planlegger denne handlingen.")
        job = await asyncio.to_thread(scheduler.create_schedule, request.title, task_type, payload, request.run_at, request.repeat_rule)
        return {"schedule": job}
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/schedules/{job_id}/cancel")
async def stop_schedule(job_id: int) -> dict:
    removed = await asyncio.to_thread(scheduler.cancel_schedule, job_id)
    if not removed:
        raise HTTPException(status_code=404, detail="Fant ikke en aktiv planlagt oppgave.")
    return {"status":"cancelled","id":job_id}


@app.get("/api/social/drafts")
async def get_social_drafts() -> dict:
    return {"drafts": await asyncio.to_thread(social_drafts.list_drafts)}


@app.post("/api/social/drafts")
async def add_social_draft(request: SocialDraftRequest) -> dict:
    try:
        draft = await asyncio.to_thread(social_drafts.create_draft, request.platform, request.video_path, request.caption, request.hashtags)
        return {"draft":draft,"publishing":"not_configured"}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/social/drafts/{draft_id}")
async def remove_social_draft(draft_id: int) -> dict:
    if not await asyncio.to_thread(social_drafts.delete_draft, draft_id):
        raise HTTPException(status_code=404, detail="Fant ikke et redigerbart utkast.")
    return {"status":"deleted","id":draft_id}


@app.post("/api/pc-control/stop")
async def stop_pc_control() -> dict:
    return await asyncio.to_thread(pc_control.stop)


@app.post("/api/pc-control/resume")
async def resume_pc_control() -> dict:
    try:
        return await asyncio.to_thread(pc_control.resume)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@app.post("/api/pc-control/tasks")
async def queue_pc_action(request: PCActionRequest) -> dict:
    if not is_granted("pc_control"):
        raise HTTPException(status_code=403, detail="Godkjenn Mus og tastatur i kontrollsenteret først.")
    if pc_control.status()["stopped"]:
        raise HTTPException(status_code=409, detail="PC-kontroll er stoppet.")
    payload = request.model_dump(exclude_none=True)
    if request.kind == "click":
        if request.x is None or request.y is None:
            raise HTTPException(status_code=400, detail="Klikkposisjon mangler.")
        title = f"Virtuelt museklikk ({request.x}, {request.y})"
        task_type = "pc_click"
    elif request.kind == "type":
        if not request.text.strip():
            raise HTTPException(status_code=400, detail="Skriveteksten kan ikke være tom.")
        title = "Skriv tekst med virtuelt tastatur"
        task_type = "pc_type"
    else:
        if not request.keys:
            raise HTTPException(status_code=400, detail="Hurtigtast mangler.")
        title = "Utfør hurtigtast: " + " + ".join(request.keys)
        task_type = "pc_hotkey"
    task = create_task(task_type, title, json.dumps(payload, ensure_ascii=False))
    return {"task": task}


@app.get("/api/tasks")
async def get_tasks() -> dict:
    return {"tasks": list_tasks()}


@app.post("/api/tasks")
async def propose_task(request: TaskCreateRequest) -> dict:
    content = request.content.strip()
    if request.task_type not in {"launch_app", "open_folder"} and not content:
        raise HTTPException(status_code=400, detail="Oppgaveinnholdet kan ikke være tomt.")
    skill_id = "memory_notes" if request.task_type == "save_memory_note" else "workspace_files" if request.task_type == "create_workspace_file" else "app_launcher"
    if not is_skill_enabled(skill_id):
        raise HTTPException(status_code=403, detail="Denne ferdigheten er deaktivert. Aktiver den i Ferdigheter først.")
    if request.task_type == "save_memory_note":
        title = "Lagre notat i JARVIS-hukommelsen"
        payload = {"content": content}
    elif request.task_type == "create_workspace_file":
        if not request.filename:
            raise HTTPException(status_code=400, detail="Filnavn mangler.")
        title = "Opprett tekstfil: " + request.filename
        payload = {"filename": request.filename, "content": content}
    elif request.task_type == "launch_app":
        if request.app_id not in {"notepad", "calculator", "paint", "explorer"}:
            raise HTTPException(status_code=400, detail="Velg et program fra JARVIS sin godkjente liste.")
        from .app_launcher import APPROVED_APPS
        title = "Åpne program: " + APPROVED_APPS[request.app_id]["name"]
        payload = {"app_id": request.app_id, "app_name": APPROVED_APPS[request.app_id]["name"]}
    else:
        if request.folder_id not in {"desktop", "documents", "downloads"}:
            raise HTTPException(status_code=400, detail="Velg en mappe fra JARVIS sin godkjente liste.")
        from .app_launcher import APPROVED_FOLDERS
        title = "Åpne mappe: " + APPROVED_FOLDERS[request.folder_id]["name"]
        payload = {"folder_id": request.folder_id, "folder_name": APPROVED_FOLDERS[request.folder_id]["name"]}
    task = create_task(
        request.task_type,
        title,
        json.dumps(payload, ensure_ascii=False),
    )
    return {"task": task}


@app.post("/api/tasks/{task_id}/approve")
async def approve_proposed_task(task_id: int) -> dict:
    try:
        task = approve_task(task_id)
    except (PermissionError, ValueError, FileExistsError, FileNotFoundError, RuntimeError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if task is None:
        raise HTTPException(status_code=404, detail="Fant ikke oppgaven.")
    return {"task": task}


@app.post("/api/tasks/{task_id}/cancel")
async def cancel_proposed_task(task_id: int) -> dict:
    try:
        task = cancel_task(task_id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if task is None:
        raise HTTPException(status_code=404, detail="Fant ikke oppgaven.")
    return {"task": task}


@app.get("/api/skills")
async def get_skills() -> dict:
    return {"skills": list_skills()}

@app.get("/api/audit")
async def get_audit_log() -> dict:
    return {"events": list_audit_events(100)}


class SkillStateRequest(BaseModel):
    enabled: bool


@app.post("/api/skills/{skill_id}/enabled")
async def update_skill_state(skill_id: str, request: SkillStateRequest) -> dict:
    skill = set_skill_enabled(skill_id, request.enabled)
    if skill is None:
        raise HTTPException(status_code=404, detail="Fant ikke ferdigheten.")
    return {"skill": skill}


@app.get("/api/files")
async def get_workspace_files() -> dict:
    if not is_skill_enabled("workspace_files"):
        raise HTTPException(status_code=403, detail="Ferdigheten Tekstfiler er deaktivert.")
    return {"files": list_text_files(), "workspace": "JARVIS/workspace"}


@app.get("/api/files/search")
async def search_files(q: str = "") -> dict:
    if not is_skill_enabled("workspace_files"):
        raise HTTPException(status_code=403, detail="Ferdigheten Tekstfiler er deaktivert.")
    try:
        results = await asyncio.to_thread(search_text_files, q)
        return {"results": results, "query": q.strip()}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/files/{filename}")
async def get_workspace_file(filename: str) -> dict:
    if not is_skill_enabled("workspace_files"):
        raise HTTPException(status_code=403, detail="Ferdigheten Tekstfiler er deaktivert.")
    from .workspace import FILENAME_PATTERN
    if not FILENAME_PATTERN.fullmatch(filename):
        raise HTTPException(status_code=400, detail="Ugyldig filnavn.")
    try:
        return read_text_file(filename)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
