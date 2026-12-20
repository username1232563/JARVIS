# JARVIS Voice Engine

## Goal

A first-class, local-first voice experience inside the Windows desktop app. The user can speak naturally, JARVIS can respond aloud, and voice controls remain visible in the app and optional Windows tray.

## VoiceStudio evaluation

The project at https://github.com/debpalash/VoiceStudio is a capable local voice studio with speech generation, voice cloning/design, transcription, dubbing and model management.

Its repository declares **AGPL-3.0-only** for the application code. Its README also warns that the default OmniVoice model weights are **CC-BY-NC** (non-commercial); model-weight terms are separate from the application-code licence. Therefore:

- Do not copy its source files into JARVIS or silently bundle its runtime.
- Do not bundle its default model weights in the JARVIS installer.
- If a later version offers a stable local API/CLI integration, treat VoiceStudio as an optional separately installed engine, document the licence and keep it isolated as a separate process.
- Check the licence for every model individually before offering it in JARVIS Model Manager, especially before any commercial use.

## JARVIS-native voice architecture

The default voice path should be independent of VoiceStudio so JARVIS can ship with a clean, maintainable licence story.

1. **Microphone capture** — Windows audio input, explicit permission and a persistent mic state indicator.
2. **Voice activity detection** — detect speech start/end locally; no audio is stored unless the user explicitly enables history.
3. **Speech-to-text (STT)** — pluggable local engine. Prefer a small/quantized model for quick commands; offer larger multilingual models as optional downloads.
4. **Assistant orchestration** — pass recognized text to the same chat/task planner used by typed input.
5. **Text-to-speech (TTS)** — pluggable local engine with streaming/chunked playback so speech starts before the full answer is generated.
6. **Audio output** — interrupt/stop button, volume control, selected voice and device settings.

## Interaction modes

- Push-to-talk is the first mode and is always available.
- Optional wake word can be enabled in settings, with a visible listening indicator and a physical/keyboard mute shortcut.
- Continuous listening is opt-in, locally processed, and immediately disabled when the mic toggle is off.
- JARVIS must never record secretly or transmit microphone audio to a cloud service by default.

## Voice identity

Provide a built-in JARVIS voice profile with adjustable speaking rate, pitch where supported, language and style. Add voice cloning only as an explicit optional feature that requires the speaker's consent and a recording they have permission to use. Never clone another person's voice without permission. Voice profiles should be stored locally and be removable.

## Performance targets

Targets, not guarantees:

- Push-to-talk UI response: immediate.
- STT: partial/final transcription streamed as available.
- TTS: begin playback from the first completed phrase/chunk rather than waiting for the whole answer.
- Keep selected small speech models warm while voice mode is active; release them when voice mode is off or memory pressure is high.
- Measure capture-to-transcript, LLM time-to-first-token, and first-audio latency separately.

The LLM's first token and the first spoken audio are different timings. A large language model may take longer than one second even if STT and TTS are fast. Provide a low-latency model preset and do not promise a universal sub-second response.

## Model downloads

Speech models are downloaded from their official source only after the user selects them. Show size, licence, language coverage, hardware requirements and disk space before download. Verify checksums when provided. Keep model files under %LOCALAPPDATA%/JARVIS/models, outside the installer. Never download model weights from arbitrary URLs supplied by model output.

## Required tests

- No microphone access before permission.
- Mic indicator accurately reflects capture state.
- Stop button cancels capture and speech playback.
- Push-to-talk works without wake-word dependencies.
- Offline STT/TTS works after model download.
- Missing model, device, or driver produces a clear error.
- Model download can resume or cleanly restart.
- Audio is not persisted by default.
- Wake-word mode is disabled by default.
