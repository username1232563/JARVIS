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
- [ ] SQLite conversation store, searchable history and explicit memory controls
- [x] Persist active model and app preferences across restarts
- [x] Expand Task Engine with a permission-scoped built-in skill registry and persistent enable/disable controls
- [x] Add a durable audit log for skill toggles and task completion/cancellation
- [ ] Automated backend and frontend tests in GitHub Actions
- [x] Structured built-in skill registry with declared permission scopes
- [ ] Audit log for skill actions and permission changes
- [x] Safe file browser limited to a dedicated JARVIS workspace
- [ ] Voice input/output with clear microphone and recording indicators
- [ ] Browser automation in an isolated browser profile, with approval before submissions
- [ ] Official OAuth integrations for email/calendar/Discord
- [ ] Windows desktop packaging and startup controls

## Safety rules
- No arbitrary shell command execution from model output.
- No hidden recording or background microphone access.
- No sending, deleting, purchasing, publishing or account changes without explicit approval.
- Treat downloaded skills and plugins as untrusted until reviewed and permission-scoped.
- Keep credentials outside Git and store them using Windows Credential Manager or another OS-backed secret store.
- Keep customer data in a dedicated workspace with clear retention and deletion controls.
