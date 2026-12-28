from __future__ import annotations

import io
import wave
from functools import lru_cache

import numpy as np
from faster_whisper import WhisperModel

from app.config import settings

WHISPER_SAMPLE_RATE = 16000
VOCABULARY_PROMPT = (
    "Question sur l'EMSI, École Marocaine des Sciences de l'Ingénieur : "
    "filières, IIR, GESI, campus, admission, frais de scolarité."
)
_PCM_DTYPES = {1: np.uint8, 2: np.int16, 4: np.int32}


@lru_cache(maxsize=1)
def _model() -> WhisperModel:
    # Téléchargé depuis Hugging Face au premier appel, puis mis en cache.
    return WhisperModel(settings.whisper_model, device="cpu", compute_type="int8")


def _decode_wav(audio: bytes) -> np.ndarray:
    # Décodage WAV sans PyAV : faster-whisper appelle av.open(metadata_errors=…),
    # argument supprimé dans PyAV >= 15.
    try:
        with wave.open(io.BytesIO(audio), "rb") as wav:
            channels = wav.getnchannels()
            width = wav.getsampwidth()
            rate = wav.getframerate()
            frames = wav.readframes(wav.getnframes())
    except (wave.Error, EOFError) as exc:
        raise ValueError("Format audio non supporté (WAV PCM attendu).") from exc

    dtype = _PCM_DTYPES.get(width)
    if dtype is None:
        raise ValueError(f"Profondeur audio non supportée : {width * 8} bits.")

    samples = np.frombuffer(frames, dtype=dtype).astype(np.float32)
    if width == 1:
        samples = (samples - 128.0) / 128.0
    else:
        samples /= float(2 ** (8 * width - 1))
    if channels > 1:
        samples = samples.reshape(-1, channels).mean(axis=1)

    if rate != WHISPER_SAMPLE_RATE and samples.size:
        duration = samples.size / rate
        target = np.linspace(0.0, duration, int(duration * WHISPER_SAMPLE_RATE), endpoint=False)
        source = np.arange(samples.size) / rate
        samples = np.interp(target, source, samples).astype(np.float32)
    return samples


def transcribe(audio: bytes) -> str:
    segments, _ = _model().transcribe(
        _decode_wav(audio),
        language=settings.whisper_language,
        vad_filter=True,
        initial_prompt=VOCABULARY_PROMPT,
    )
    return " ".join(segment.text.strip() for segment in segments).strip()
