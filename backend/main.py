"""FastAPI application exposing the WebSocket command pipeline."""

import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

import config
from asr_engine import ASREngine
from nlu_engine import NLUEngine

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Lifespan: instantiate heavy models once and share them across connections.
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting V-SlicerVoice backend...")
    app.state.asr = ASREngine()
    app.state.nlu = NLUEngine()
    logger.info("Models ready. Listening on %s:%s", config.HOST, config.PORT)
    yield
    logger.info("Shutting down V-SlicerVoice backend...")


app = FastAPI(
    title="V-SlicerVoice Backend",
    description="WebSocket backend that turns voice commands into medical-viewer actions.",
    version="0.1.0",
    lifespan=lifespan,
)

# Allow local frontend (file:// or served from another origin during development).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def health_check() -> dict:
    """Lightweight health check for load balancers / Cloud Run."""
    return {
        "status": "ok",
        "service": "v-slicervoice-backend",
        "asr_ready": hasattr(app.state, "asr"),
        "nlu_ready": hasattr(app.state, "nlu"),
    }


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    await websocket.accept()
    logger.info("Client connected via WebSocket: %s", websocket.client)

    asr: ASREngine = app.state.asr
    nlu: NLUEngine = app.state.nlu

    try:
        while True:
            # Receive binary audio blob from the browser.
            audio_data = await websocket.receive_bytes()
            logger.info("Received audio chunk: %d bytes", len(audio_data))

            # Step 1: speech-to-text
            transcript = ""
            try:
                transcript = asr.transcribe(audio_data)
                logger.info("ASR output: %s", transcript)
            except Exception as exc:
                logger.exception("ASR failed")
                await websocket.send_json({
                    "transcript": "",
                    "command": {"action": "error", "value": 1.0},
                    "error": f"ASR error: {exc}",
                })
                continue

            # Step 2: intent parsing
            try:
                command = nlu.parse_command(transcript) if transcript else {"action": "unknown", "value": 1.0}
                logger.info("NLU output: %s", command)
            except Exception as exc:
                logger.exception("NLU failed")
                command = {"action": "unknown", "value": 1.0}

            # Step 3: respond
            await websocket.send_json({
                "transcript": transcript,
                "command": command,
            })

    except WebSocketDisconnect:
        logger.info("Client disconnected: %s", websocket.client)
    except Exception as exc:
        logger.exception("Unexpected WebSocket error")
        try:
            await websocket.close(code=1011, reason=str(exc))
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Local development entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=config.HOST,
        port=config.PORT,
        log_level="info",
    )
