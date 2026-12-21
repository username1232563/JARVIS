# JARVIS AI Core

JARVIS AI Core is a provider router, not a newly trained foundation model. It keeps one JARVIS conversation and task interface while allowing different model backends.

## Supported providers

- **Ollama:** local models served from the existing Ollama installation. The active Ollama model is used.
- **Claude:** Anthropic Messages API. A Claude Console developer API key is required. JARVIS stores the key in the Windows Credential Manager through Python keyring; it is not stored in SQLite or committed to the repository.
- **ChatGPT Codex:** uses the locally installed Codex CLI and its own login session. JARVIS invokes `codex exec` with JSONL output, ephemeral session state, a temporary working directory, and a read-only sandbox. The chat integration cannot edit the user's files or run write operations.

## Setup

### Ollama
Start Ollama and select an installed model in the existing Model Library. No cloud key is required.

### Claude
Create a developer API key in Claude Console, then paste it into the JARVIS AI Core panel. The key is stored in the operating system credential vault. API usage may be billed separately from a Claude chat subscription.

### Codex
Install Codex CLI and sign in using its official flow. In PowerShell, run:

```powershell
codex login
codex login status
```

JARVIS checks the local CLI login status and reuses the Codex authentication managed by Codex itself. Do not copy `~/.codex/auth.json` into GitHub or paste it into JARVIS.

## Routing and safety

The selected provider answers normal chat messages and generates structured task plans. The task planner still validates every proposed step against JARVIS's allowlist and permission checks. Model output is untrusted data; it cannot introduce arbitrary shell commands or bypass task approval.

Codex chat requests use a fresh temporary working directory and read-only sandbox. A separate, explicitly approved coding workflow would be needed before Codex could edit a selected project.

Cloud provider calls require internet access. Ollama can remain fully local. Switching providers does not grant new PC, file, browser, or social permissions.

## Current limitations

- Cloud-provider responses currently arrive as one complete response rather than token-by-token streaming.
- Claude model name can be overridden in the AI Core panel; otherwise JARVIS uses its configured default.
- Codex CLI must already be installed and authenticated on the Windows PC.
- Voice, screen vision, and tool execution are separate JARVIS subsystems; provider selection does not automatically grant those capabilities.
