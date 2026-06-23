"""Centralized configuration for the V-SlicerVoice backend.

All environment-aware settings live here so the rest of the codebase
remains easy to read and test.
"""

import os
from pathlib import Path

# Base paths
BASE_DIR = Path(__file__).resolve().parent
MODELS_DIR = BASE_DIR / "models"

# WebSocket / Server
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8080"))

# ASR (faster-whisper)
# If a local converted CTranslate2 checkpoint exists, use it; otherwise fall
# back to the official tiny model name and let faster-whisper download it.
WHISPER_MODEL_PATH = os.getenv("WHISPER_MODEL_PATH", str(MODELS_DIR / "whisper-tiny-ct2"))
WHISPER_DEVICE = os.getenv("WHISPER_DEVICE", "cpu")
WHISPER_COMPUTE_TYPE = os.getenv("WHISPER_COMPUTE_TYPE", "int8")
WHISPER_BEAM_SIZE = int(os.getenv("WHISPER_BEAM_SIZE", "5"))
WHISPER_LANGUAGE = os.getenv("WHISPER_LANGUAGE", "vi")

# NLU (llama-cpp-python)
LLM_MODEL_PATH = os.getenv("LLM_MODEL_PATH", str(MODELS_DIR / "gemma-2b-it-q4.gguf"))
LLM_N_CTX = int(os.getenv("LLM_N_CTX", "512"))
LLM_N_THREADS = int(os.getenv("LLM_N_THREADS", "2"))
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "64"))
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.1"))
