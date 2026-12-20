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
- [ ] SQLite conversation store, searchable history and explicit memory controls
- [ ] Persist active model and app preferences across restarts
- [ ] Automated backend and frontend tests in GitHub Actions
- [ ] Structured tool registry with schemas, permission scopes and audit log
- [ ] Safe file browser limited to a user-approved JARVIS workspace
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
