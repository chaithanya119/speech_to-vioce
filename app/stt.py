"""Self-hosted speech-to-text using faster-whisper (open-source Whisper)."""
import threading
from typing import Optional, Tuple

import numpy as np

from . import config

_model = None
_load_lock = threading.Lock()
_run_lock = threading.Lock()  # one inference at a time (CPU friendly)


def get_model():
    global _model
    if _model is None:
        with _load_lock:
            if _model is None:
                from faster_whisper import WhisperModel

                print(f"[stt] loading Whisper '{config.WHISPER_MODEL}' ...")
                _model = WhisperModel(
                    config.WHISPER_MODEL,
                    device=config.WHISPER_DEVICE,
                    compute_type=config.WHISPER_COMPUTE_TYPE,
                )
                print("[stt] model ready")
    return _model


def transcribe(
    audio: np.ndarray, language: Optional[str] = None, beam_size: int = 1
) -> Tuple[str, Optional[str]]:
    """audio: float32 mono 16 kHz in [-1, 1]. language: None = auto-detect."""
    model = get_model()
    prompt = config.INITIAL_PROMPT if language in (None, "hi") else None
    with _run_lock:
        segments, info = model.transcribe(
            audio,
            language=language,
            task="transcribe",
            beam_size=beam_size,
            vad_filter=True,
            condition_on_previous_text=False,
            initial_prompt=prompt,
        )
        text = " ".join(s.text.strip() for s in segments).strip()
    return text, info.language
