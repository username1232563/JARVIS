# JARVIS AI

JARVIS is a local-first personal AI assistant for Windows. The current stack is React + Vite, FastAPI and a locally running Ollama instance. SQLite uses WAL mode and cached schema initialization to avoid repeating setup work on every request.

## Current features

- Local chat through Ollama with token-by-token streaming, so text appears while the model is generating.\n- Local Windows text-to-speech through the installed SAPI voice; assistant replies include a read-aloud control.
- Reused HTTP connections, bounded conversation context and a 10-minute model keep-alive to reduce avoidable overhead.
- Conversation context is sent with each chat request; only the latest 12 user/assistant turns and 12 recent memory notes are included. Browser history cannot inject system messages.
- Chat history is saved in the browser on the current device.
- SQLite stores approved memory notes and the active model selection across backend restarts.
- Memory notes can be viewed, added and deleted in the dashboard; saved notes are included as context in later chats.
- Model manager: list installed models, download models with live progress, choose the active model and remove inactive models.
- API health status, clearer timeout errors and response timing (time to first token and total time).
- Built-in Skill Engine with a registry, permission declarations, persistent enable/disable controls and execution checks at approval time.
- Audit history for skill activation changes and task completion/cancellation.
- Dashboard file manager for the dedicated text workspace; file creation requires task approval.
- Localhost-only backend defaults and explicit confirmation before deleting a model.

## Requirements

- Windows 10/11
- Python 3.11+
- Node.js (LTS recommended)
- Ollama installed and running

## Start JARVIS

Open PowerShell in the repository folder.

Backend (first terminal):

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

Dashboard (second terminal):

```powershell
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite (normally http://127.0.0.1:5173).

## Local voice\n\nOn Windows, install dependencies with `pip install -r requirements.txt`. Select **Les opp** under an assistant reply to speak it with the Windows voice installed on the PC. Speech is local. Microphone input and voice cloning are not yet implemented. See `docs/VOICE-ENGINE.md` for the VoiceStudio licence review and consent requirements.\n\n## Model manager

Open **AI-modeller** in the dashboard. Enter an Ollama model name, for example `llama3.2:3b`, and select **Last ned**. Downloads are handled by the local Ollama service and may take time or use substantial disk space.

You can select an installed model as active. The selection is saved in SQLite and restored when the backend starts. JARVIS prevents deleting the currently active model.

## Configuration

Optional PowerShell environment variables:

```powershell
$env:JARVIS_OLLAMA_MODEL = "gpt-oss:20b"
$env:JARVIS_OLLAMA_URL = "http://127.0.0.1:11434"
```

## API

- `GET /api/health` — backend and Ollama status.
- `POST /api/chat` — chat with recent conversation context.
- `GET /api/memory`, `POST /api/memory`, `DELETE /api/memory/{id}` — manage user-approved memory notes.
- `GET /api/models` — list installed models.
- `POST /api/models/pull` — stream model download progress.
- `POST /api/models/active` — choose an installed model.
- `DELETE /api/models/{model_name}` — remove a model.

## Safety and privacy

The backend binds to localhost in the documented startup command. Do not expose it to the public internet without authentication, authorization, rate limits and a security review. Never commit API keys, passwords, OAuth tokens, customer files or private videos.

JARVIS must not execute arbitrary shell commands or perform sensitive external actions without a separate permission-limited tool and user confirmation. The file workspace is intentionally limited to plain `.txt` files and does not provide access to arbitrary PC folders. Only reviewed built-in skills are currently registered; toggling a skill off blocks its API access and pending task execution. Disabling memory also removes saved notes from future model prompts. There is no third-party skill installation or arbitrary plugin execution. Model downloads can consume significant storage, RAM and bandwidth. Chat history currently stays in this browser's local storage and is not encrypted or synchronized.

## Product direction

JARVIS is being developed as a Windows desktop application (`.exe`), not as a browser product. The desktop architecture and packaging requirements are documented in `docs/WINDOWS-DESKTOP.md`. The 50-entry extension catalog is in `extensions/catalog.json`; entries are planned until implemented, tested and permission-gated. The local voice architecture is documented in `docs/VOICE-ENGINE.md`, and in-app AI/speech model management in `docs/MODEL-MANAGER.md`.

## Planned work

1. **AI Task Planner:** turn natural-language requests into structured, permission-checked task proposals; show a plan, required permissions and expected changes; execute only after explicit approval.
2. Persistent local conversation database and searchable memory.
3. Settings page and model configuration persistence.
4. Permission-controlled file tools with a sandbox.
5. Voice input and speech output.
6. Browser research and automation with approval gates.
7. Optional integrations (email, Discord and calendar) using official APIs and explicit account authorization.
8. Packaging as a Windows desktop app.
