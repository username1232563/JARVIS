"""FastAPI entry point for JARVIS."""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import httpx

from .ollama_client import OLLAMA_MODEL, OLLAMA_URL, generate_reply

app = FastAPI(title="JARVIS API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)


class ChatResponse(BaseModel):
    reply: str
    model: str


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "name": "JARVIS", "model": OLLAMA_MODEL}


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    try:
        reply = await generate_reply(request.message.strip())
        return ChatResponse(reply=reply, model=OLLAMA_MODEL)
    except httpx.ConnectError as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Could not connect to Ollama at {OLLAMA_URL}. Make sure Ollama is running.",
        ) from exc
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Ollama returned HTTP {exc.response.status_code}.",
        ) from exc
    except (httpx.TimeoutException, RuntimeError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
