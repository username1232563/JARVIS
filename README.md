# JARVIS AI

A local-first personal AI assistant for Windows, powered by Ollama.

## Current milestone

This repository starts with a working foundation:
- FastAPI backend
- Ollama chat connection
- React + Vite dashboard
- Explicit approval boundaries for sensitive actions

The assistant does **not** execute arbitrary shell commands, send messages, delete files, make purchases, or change accounts automatically. Those capabilities must be added as separate, permission-limited tools with confirmation.

## Requirements

- Windows 10/11
- Python 3.11+
- Node.js
- Ollama installed and running
- A model available in Ollama (default: `gpt-oss:20b`)

## Run the backend

From the repository root:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend health: http://127.0.0.1:8000/api/health

## Run the dashboard

In a second PowerShell window:

```powershell
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite.

## Configuration

Set an optional model override before starting the backend:

```powershell
$env:JARVIS_OLLAMA_MODEL = "gpt-oss:20b"
$env:JARVIS_OLLAMA_URL = "http://127.0.0.1:11434"
```

## Project structure

```text
backend/
  app/
    main.py
    ollama_client.py
frontend/
  src/
    App.jsx
    main.jsx
    style.css
requirements.txt
```

Never commit API keys, passwords, OAuth tokens, customer files, or private videos.
