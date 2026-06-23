"""Automatic Speech Recognition engine backed by faster-whisper."""

import io
import logging
from pathlib import Path
from typing import Optional

from faster_whisper import WhisperModel

import config

logger = logging.getLogger(__name__)


class ASREngine:
    """Transcribes raw audio bytes (WAV/WebM) into Vietnamese text."""

    def __init__(
        self,
        model_path: Optional[str] = None,
        device: Optional[str] = None,
        compute_type: Optional[str] = None,
    ) -> None:
        model_path = model_path or config.WHISPER_MODEL_PATH
        device = device or config.WHISPER_DEVICE
        compute_type = compute_type or config.WHISPER_COMPUTE_TYPE

        # Prefer a local CTranslate2 checkpoint. If it does not exist, treat the
        # value as a HuggingFace model name (e.g. "tiny") and let faster-whisper
        # download / cache it automatically.
        if Path(model_path).exists():
            logger.info("Loading local Whisper checkpoint from %s", model_path)
            effective_path = model_path
        else:
            logger.warning(
                "Local checkpoint %s not found; falling back to model name '%s'",
                model_path,
                Path(model_path).name,
            )
            effective_path = Path(model_path).name  # e.g. "tiny"

        self.model = WhisperModel(
            effective_path,
            device=device,
            compute_type=compute_type,
        )

    def transcribe(self, audio_bytes: bytes) -> str:
        """Transcribe raw audio bytes and return the stripped text."""
        if not audio_bytes:
            return ""

        audio_file = io.BytesIO(audio_bytes)
        segments, info = self.model.transcribe(
            audio_file,
            beam_size=config.WHISPER_BEAM_SIZE,
            language=config.WHISPER_LANGUAGE,
        )
        logger.debug("Audio language: %s, probability: %.2f", info.language, info.language_probability)

        text = "".join(segment.text for segment in segments)
        return text.strip()
