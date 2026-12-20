# JARVIS Model Manager

## Product goal

Manage chat, speech-to-text, text-to-speech and optional vision models inside the JARVIS Windows app. Users should not need to open PowerShell or install model tooling manually for normal supported workflows.

## Model categories

- Chat / reasoning: Ollama models and compatible local runtimes.
- Speech-to-text: local transcription models.
- Text-to-speech: local voice generation models.
- Wake word / VAD: small always-on audio detection models.
- Vision: optional image understanding models.

## User experience

Each model card should show:

- Name, provider and category.
- Download size and installed disk usage.
- Licence and permitted-use notes.
- Supported languages.
- CPU/GPU/RAM/VRAM requirements where known.
- Download, pause/resume, cancel, verify, select, update and remove controls.
- Clear states: available, downloading, verifying, installed, active, failed, incompatible.

Never imply a model is installed until its files and metadata have been verified.

## Runtime design

- The JARVIS installer contains the app and lightweight runtime components, not multi-gigabyte model weights.
- Models are downloaded on demand from a curated manifest and stored in %LOCALAPPDATA%/JARVIS/models.
- The manifest pins provider, immutable model identifier/revision, expected files, checksums when available, licence URL, source URL and compatibility metadata.
- Only curated model IDs are selectable. Never execute downloaded model files as programs.
- Keep one active chat model by default. Voice models can be loaded separately and released independently.
- Show warm/cold state and load duration; offer an option to unload models to free memory.
- Do not download or install a model just because an AI response asks for it.

## Performance strategy

- Offer a fast preset designed for low latency and a quality preset for larger models.
- Keep the chosen chat model warm when the user enables that option.
- Stream text immediately and stream TTS phrase-by-phrase.
- Avoid loading a large chat model and multiple speech models onto limited VRAM at once.
- Provide a short benchmark in settings that reports measured local speed rather than promising a fixed response time.

## Security and licence

- HTTPS downloads only, pinned known sources, checksum verification where available.
- Display each model's licence before download and keep model licence metadata alongside the files.
- Do not bundle non-commercial model weights in a distributable JARVIS installer.
- Secrets and provider tokens never belong in the model catalogue or Git repository.
