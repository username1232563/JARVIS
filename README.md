# JARVIS AI

JARVIS is a local-first Windows desktop AI assistant. It uses a React + Vite interface, a FastAPI backend, SQLite for local data and Ollama for local language models.

## Working features

- Streamed chat with Ollama, bounded context and a stop-generation control.
- Export the current conversation as a local text file.
- Command Center with live Ollama state, loaded models, approval queue, extension status and PC metrics when enabled.
- Model manager: list, download, activate and remove local Ollama models.
- Local chat history in the current browser profile.
- Searchable SQLite memory with tags and pinned notes prioritized in later AI chats.
- Approval queue for supported local actions.
- Restricted text-file workspace; new files require approval.\n- Search within the JARVIS workspace without scanning the rest of the PC.
- Built-in skill registry with enable/disable controls, searchable extension catalogue, status filters and an audit log.
- Keyboard shortcuts: `Ctrl+K` focuses chat; `Esc` stops an active response.
- Local Windows text-to-speech with selectable installed SAPI voices, plus an optional VoiceStudio local API bridge for saved voice profiles.
- Optional PC overview for CPU, RAM, disk and NVIDIA GPU metrics. Enable **PC-oversikt** in **Ferdigheter** before opening the panel. GPU metrics require `nvidia-smi`.
- Allowlisted Windows app launcher plus shortcuts to Desktop, Documents and Downloads. Enable **Appstarter** and approve every launch/open action in **Oppgaver**.
- Permission Manager with deny-by-default access grants, approval-gated virtual mouse/keyboard actions and an emergency PC-control stop switch. See [PC control documentation](docs/PC-CONTROL.md).
- Local AI agent planner, screen capture and optional vision-model analysis, approval-gated browser actions, recurring task schedules and local social-post drafts. See [autonomy documentation](docs/AUTONOMY.md).
- JARVIS AI Core with provider routing for Ollama, Claude API and ChatGPT Codex CLI. Claude keys are stored in the Windows Credential Manager. See [AI Core documentation](docs/AI-CORE.md).
- JARVIS local model builder: create and activate a dedicated `jarvis-assistant:latest` Ollama model from an installed base model, with JARVIS task-planning behavior and safety rules. See [the JARVIS model pack](models/jarvis/README.md).

## Windows desktop app

The repository builds a Windows x64 NSIS installer through GitHub Actions. The installer includes the JARVIS UI and backend, but not Ollama or multi-gigabyte AI model weights.

1. Open the [GitHub Actions page](https://github.com/username1232563/JARVIS/actions/workflows/windows-desktop.yml).
2. Open the latest successful **Build JARVIS Windows installer** run.
3. Download the **JARVIS-Windows-Installer** artifact.
4. Install JARVIS and make sure Ollama is installed and running with at least one model.

The installer is currently unsigned, so Windows SmartScreen may show a warning. A successful CI build confirms packaging, not that every feature has been tested on every PC.

## Development setup

Requirements: Windows 10/11, Python 3.11+, Node.js 22 and Ollama.

Install backend dependencies:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Run the backend:

```powershell
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

In another PowerShell window, run the desktop development UI:

```powershell
npm install
npm run dev
```

Or run the browser UI directly:

```powershell
cd frontend
npm install
npm run dev
```

## Local voice

On Windows, **Les opp** under an assistant reply uses the installed Windows SAPI voice. Speech is processed locally. Microphone input is supported through local transcription. Voice cloning is provided by an optional separately installed VoiceStudio instance through its loopback OpenAI-compatible speech API. Save a voice profile in VoiceStudio, paste its profile ID into JARVIS → Stemme, and enable it to use that voice for read-aloud. Only use voices with the speaker’s explicit permission. VoiceStudio code is AGPL-3.0; downloaded models and tokenizers have separate terms, and the default OmniVoice weights are marked non-commercial. Review the model terms before any commercial use. See [VOICE-ENGINE](docs/VOICE-ENGINE.md).

## API

- `GET /api/health` — backend and Ollama status.
- `POST /api/chat/stream` — streamed chat; accepts an optional AI provider selection.
- `GET /api/ai/providers`, `POST /api/ai/providers/select`, `PUT/DELETE /api/ai/providers/claude-key` — AI provider status, selection and secure Claude key management.
- `GET /api/models`, `GET /api/models/runtime`, `POST /api/models/pull`, `POST /api/models/active` — local model management.
- `GET /api/models/jarvis/status`, `POST /api/models/jarvis/create` — build and activate the local JARVIS model from an installed Ollama base model.
- `GET /api/voice/voices`, `POST /api/voice/selection`, `POST /api/voice/speak` — local Windows voice output.\n- `GET /api/voice/voicestudio/status`, `POST /api/voice/voicestudio/settings`, `POST /api/voice/voicestudio/speak` — optional VoiceStudio loopback bridge.
- `GET /api/memory/search`, `POST /api/memory/{id}/metadata` — search, tag and pin memory notes.
- `GET /api/extensions/catalog` — extension catalogue and implementation status.
- `GET /api/folders` — allowlisted Windows folders; opening requires approval.
- `GET/POST /api/memory`, `DELETE /api/memory/{id}` — local memory notes.
- `GET /api/tasks`, `POST /api/tasks` — proposed actions and approval queue.
- `GET /api/skills`, `POST /api/skills/{id}/enabled` — skill permissions.
- `GET /api/system/status` — read-only PC metrics; requires the PC status skill.
- `GET /api/files` — restricted JARVIS text workspace.

## Safety and privacy

The backend binds to loopback in the documented startup command. Do not expose it to the public internet without authentication, authorization, rate limits and a security review. Never commit API keys, passwords, OAuth tokens or private customer files.

JARVIS does not execute arbitrary model-generated shell commands. File access is limited to its own text workspace. Sensitive actions such as external messages, calls, payments, publishing, file deletion and software installation must use permission-limited integrations and explicit user confirmation. Chat history currently stays in this browser profile's local storage and is not encrypted or synchronized.

## Extension roadmap

The 50-entry catalogue is in [extensions/catalog.json](extensions/catalog.json). The Command Center summarizes implemented modules and active skills. Search and filter the catalogue in **Ferdigheter**. A catalogue entry is not automatically a working feature: it is marked implemented only when a real handler, tests and permission checks exist. See [EXTENSIONS](docs/EXTENSIONS.md), [DESKTOP BUILD](docs/DESKTOP-BUILD.md) and [ROADMAP](docs/ROADMAP.md).
