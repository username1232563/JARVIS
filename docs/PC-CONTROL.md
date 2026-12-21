# JARVIS PC control and permissions

The PC-control foundation is deliberately disabled by default.

## Current capabilities

- Persistent permission grants for mouse/keyboard, screen reading, browser control, extended file access and social publishing.
- A local control panel to grant or revoke each permission.
- Mouse click, text input and a small allowlist of keyboard shortcuts through PyAutoGUI.
- Every input action is added to the existing task queue and must be approved individually.
- Emergency stop persists across restarts. PC control starts in the stopped state.
- PyAutoGUI's fail-safe is enabled; moving the physical mouse to the upper-left corner raises its fail-safe exception.

## Safety boundaries

JARVIS does not run arbitrary shell commands or model-generated scripts. The current PC adapter does not expose unrestricted key combinations, drag-and-drop, file deletion, payments, account settings or unattended publishing. Those need separate reviewed integrations and explicit confirmation flows.

Permission grants are local application preferences, not proof that an external website has authorized an integration. TikTok and other social publishing must use supported official APIs and must show the final video, account and caption for confirmation before publishing.

## Setup

Install the latest JARVIS Windows installer. The build installs the pyautogui dependency. Open the Command Center, approve **Mus og tastatur**, then resume PC control. Queue an action and approve it from the panel before it runs.

The screen-read, browser, extended-file and social-publishing permissions are currently placeholders for later modules; granting them does not activate functionality that has not been implemented.