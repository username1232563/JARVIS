"""Local, on-device speech-to-text using faster-whisper."""

import os
import threading
from pathlib import Path

MODEL_NAME = "base"
_model = None
_model_lock = threading.Lock()


def model_directory() -> Path:
    root = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / ".local" / "share"))
    path = root / "JARVIS" / "models"
    path.mkdir(parents=True, exist_ok=True)
    return path


def speech_status() -> dict:
    try:
        from faster_whisper import WhisperModel  # noqa: F401
        installed = True
    except ImportError:
        installed = False
    model_path = model_directory()
    downloaded = any(model_path.rglob("model.bin"))
    return {
        "available": installed,
        "model": MODEL_NAME,
        "model_downloaded": downloaded,
        "model_loaded": _model is not None,
        "offline_after_download": True,
        "model_directory": str(model_path),
    }


def transcribe_audio_file(audio_path: str) -> dict:
    """Transcribe an audio file locally; never sends audio to a remote service."""
    global _model
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError(
            "Talegjenkjenning mangler. Installer JARVIS på nytt med tale-pakken."
        ) from exc

    with _model_lock:
        if _model is None:
            _model = WhisperModel(
                MODEL_NAME,
                device="cpu",
                compute_type="int8",
                cpu_threads=max(2, min(8, os.cpu_count() or 4)),
                download_root=str(model_directory()),
            )

    segments, info = _model.transcribe(
        audio_path,
        beam_size=3,
        vad_filter=True,
        condition_on_previous_text=False,
    )
    text = " ".join(segment.text.strip() for segment in segments).strip()
    return {
        "text": text,
        "language": getattr(info, "language", None),
        "language_probability": round(float(getattr(info, "language_probability", 0.0)), 3),
        "duration": round(float(getattr(info, "duration", 0.0)), 2),
        "model": MODEL_NAME,
        "engine": "faster-whisper-local",
    }
