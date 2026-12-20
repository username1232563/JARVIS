# JARVIS development roadmap

This roadmap is ordered by dependency and safety.

## Foundation
- [x] FastAPI service and React dashboard
- [x] Local Ollama chat
- [x] Conversation context in requests
- [x] List, download, select and remove local models
- [x] Browser-local chat history

## Next engineering milestones
- [x] SQLite settings and user-managed memory notes
- [x] Task Engine foundation: persistent task queue, approval/cancel lifecycle and allowlisted actions
- [x] Sandboxed text workspace: list/read text files and create new files only after approval
- [x] Token-streaming chat with visible time-to-first-token and total response timing
- [x] Reuse Ollama HTTP connections and keep the selected model warm between requests
- [x] Bound chat history and memory context to reduce prompt size
- [x] Cache SQLite schema initialization and enable WAL for better concurrent local access
- [x] Search text files inside the restricted JARVIS workspace\n- [ ] AI Task Planner: convert natural-language requests into structured proposals with a permission preview and explicit approval before execution
- [ ] SQLite conversation store, searchable history and explicit memory controls
- [x] Persist active model and app preferences across restarts
- [x] Expand Task Engine with a permission-scoped built-in skill registry and persistent enable/disable controls
- [x] Add a durable audit log for skill toggles and task completion/cancellation
- [x] Automated backend and frontend tests in GitHub Actions
- [x] Structured built-in skill registry with declared permission scopes
- [x] Audit log for skill actions and permission changes
- [x] Safe file browser limited to a dedicated JARVIS workspace
- [ ] Voice Engine: push-to-talk, local STT/TTS, interruptible speech and visible microphone state
- [ ] Optional wake word with local processing and explicit opt-in
- [ ] In-app Model Manager for chat, STT, TTS, VAD and optional vision models
- [ ] Optional isolated VoiceStudio engine integration after licence/API review
- [ ] Browser automation in an isolated browser profile, with approval before submissions
- [ ] Official OAuth integrations for email/calendar/Discord
- [ ] Windows desktop shell (Electron), local UI serving and controlled backend lifecycle
- [ ] PyInstaller backend bundle and Windows installer (.exe) through CI
- [ ] Extension Manager UI backed by the 50-entry catalog; implement and test extensions in priority order
- [x] Safe allowlisted Windows app launcher with per-launch approval
- [ ] Windows startup controls and signed release installer

## Safety rules
- No arbitrary shell command execution from model output.
- No hidden recording or background microphone access.
- No sending, deleting, purchasing, publishing or account changes without explicit approval.
- Treat downloaded skills and plugins as untrusted until reviewed and permission-scoped.
- Keep credentials outside Git and store them using Windows Credential Manager or another OS-backed secret store.
- Keep customer data in a dedicated workspace with clear retention and deletion controls.
