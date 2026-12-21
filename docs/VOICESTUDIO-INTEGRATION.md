# VoiceStudio integration

JARVIS can use a separately installed VoiceStudio instance for local cloned-voice playback.

## Setup

1. Install VoiceStudio using its official Windows installer: https://github.com/debpalash/VoiceStudio
2. Start VoiceStudio and complete its first-run setup.
3. In VoiceStudio, create and save a voice profile using only your own voice or a recording whose speaker has explicitly agreed.
4. Copy the saved voice profile ID from VoiceStudio.
5. Open JARVIS → Stemme, check the connection, paste the profile ID, enable VoiceStudio and save.

VoiceStudio's local OpenAI-compatible speech endpoint is expected at `http://127.0.0.1:3900/v1/audio/speech`. JARVIS does not bundle VoiceStudio, its Python runtime, or model weights. The optional bridge uses loopback only; it does not accept arbitrary remote URLs or transmit reference recordings.

## Compatibility and licensing

- VoiceStudio application code is AGPL-3.0-only. If JARVIS distributes modified VoiceStudio code or a combined derivative, obtain appropriate licensing advice and comply with AGPL source-offer requirements. JARVIS currently integrates only through the documented local HTTP API and does not copy VoiceStudio source.
- Model weights, tokenizers and generated outputs have separate terms. The default OmniVoice weights are marked CC-BY-NC, with additional tokenizer terms; do not assume they permit commercial use.
- VoiceStudio and JARVIS must only be used to clone a speaker with that speaker's explicit permission.
- VoiceStudio and its models are installed separately; first-run model downloads may require substantial disk space and GPU memory.
