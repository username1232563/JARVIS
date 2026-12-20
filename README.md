# JARVIS AI

JARVIS is a local-first personal AI assistant for Windows. The current stack is React + Vite, FastAPI and a locally running Ollama instance.

## Current features

- Local chat through Ollama.
- Conversation context is sent with each chat request.
- Chat history is saved in the browser on the current device.
- SQLite stores approved memory notes and the active model selection across backend restarts.
- Memory notes can be viewed, added and deleted in the dashboard; saved notes are included as context in later chats.
- Model manager: list installed models, download models with live progress, choose the active model and remove inactive models.
- API health status and clear connection errors.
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

## Model manager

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

## Planned work

1. Persistent local conversation database and searchable memory.
2. Settings page and model configuration persistence.
3. Permission-controlled file tools with a sandbox.
4. Voice input and speech output.
5. Browser research and automation with approval gates.
6. Optional integrations (email, Discord and calendar) using official APIs and explicit account authorization.
7. Packaging as a Windows desktop app.
