# JARVIS autonomy features

## Agent planning
The local Ollama model can turn a natural-language goal into a plan of up to eight allowlisted actions. The planner accepts only browser URL opening, approved app/folder launches, basic mouse clicks, text input and a reviewed shortcut allowlist. Each action is created as an approval-required task. The planner cannot execute shell commands or model-generated code.

## Screen understanding
Screen capture requires the separate **Skjermlesing** permission. JARVIS can show a local screenshot. AI analysis additionally requires an Ollama model whose reported capabilities include `vision`; a text-only model such as the current default may return a clear unsupported-model response. Screen images are sent only to the local Ollama service.

## PC and browser automation
Browser permission gates opening ordinary HTTP/HTTPS URLs in the default browser. Mouse and keyboard actions require **Mus og tastatur**, PC control to be resumed, and approval of each queued action. Shortcuts are restricted to a small allowlist. PyAutoGUI fail-safe remains enabled.

## Scheduler
One-time, daily and weekly schedules are stored in local SQLite. When a schedule becomes due, JARVIS creates a normal approval-queue task. It does not automatically click, type, publish, or open a site without approval. Scheduled tasks are local to the PC and only progress while JARVIS is running.

## Social publishing
The social workspace currently stores local TikTok, YouTube Shorts and Instagram Reels drafts (video path, caption and hashtags). It does not upload or publish videos. Real publishing needs official platform developer access, OAuth account authorization, supported media-upload flows and a final per-post confirmation. Do not automate around platform login protections or reuse another person's session.

## Remaining limitations
- No general-purpose visual click targeting yet; coordinates are not guessed by the planner.
- Browser automation currently opens approved URLs; it does not yet inspect or operate arbitrary page controls.
- No official TikTok OAuth/API integration is configured.
- Schedules create approval requests rather than running unattended.
