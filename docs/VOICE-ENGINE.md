# JARVIS Voice Engine

## Implemented in this milestone

- Local Windows text-to-speech uses the installed Windows SAPI voice through `pyttsx3`.
- Assistant messages have a **Les opp** control.
- Text is sent only to the local JARVIS backend; this feature does not upload or store audio.
- The endpoint limits text to 2,500 characters and runs speech on a worker thread.
- Voice output availability is reported by `GET /api/voice/status`.

This is a first working speech-output step, not voice cloning or microphone input. The selected Windows voice is the voice currently installed on the PC.

## VoiceStudio evaluation

[VoiceStudio](https://github.com/debpalash/VoiceStudio) provides local voice generation, cloning, transcription, dubbing and model management. Its application code is licensed **AGPL-3.0-only**. Its README identifies the default OmniVoice weights as **CC-BY-NC**, with separate terms for other model assets.

JARVIS must not copy source files into its own codebase or redistribute model weights without satisfying their separate licences. A safe integration path is to treat VoiceStudio as an optional, separately installed desktop engine and communicate through a documented local interface or command-line entry point. Before bundling or linking it into a combined installer, review the AGPL obligations and include the corresponding source/notices as required. The default non-commercial weights must not be offered for commercial sales work.

## Voice identity and consent

Voice cloning is only available for a voice the user owns or has explicit permission to clone. Before creating a profile, JARVIS must record the speaker's affirmative consent, identify the permitted use, keep the reference recording local, label generated speech as AI-generated where it is shared, and provide deletion of both the profile and source recording. Never clone a real person's voice to deceive listeners or impersonate them.

## Next milestones

1. Push-to-talk microphone capture and local speech-to-text.
2. Streaming TTS chunks and a stop-speaking control.
3. VoiceStudio adapter using its documented local interface, after validating the API and model licences.
4. Consent-gated voice profile manager.
5. Wake-word mode as opt-in only, with a visible microphone indicator and instant mute.


## Local microphone input (implemented)

JARVIS records only after the user presses the microphone button. The audio is sent to the local loopback API, transcribed with faster-whisper on the PC (CPU INT8), and the temporary recording is deleted after transcription. No audio is sent to a cloud speech service.

The first transcription downloads the multilingual `base` model from Hugging Face into `%LOCALAPPDATA%\\JARVIS\\models`. This is an additional download of roughly 145 MB; after it is cached, transcription can run offline. The model detects the spoken language automatically, including Norwegian and English. The current recording limit is 45 seconds and the backend upload limit is 15 MB.

The user must grant microphone permission through the operating system / app. Transcribed text is inserted into the chat input and is not sent until the user presses Send.

## Voice-controlled PC actions

Only exact open/start requests for the built-in allowlist are recognized (Calculator, Notepad, Paint, File Explorer, Desktop, Documents, Downloads). JARVIS creates an approval task; it does not launch anything until the user approves it in Tasks. Unknown commands are treated as normal chat. No shell commands, arbitrary paths, file deletion, or generated code are executed from speech.
