"""WebSocket endpoint: browser streams 16 kHz PCM16 audio, server returns
partial + final transcripts and stores finals in PostgreSQL."""
import asyncio
import json
from typing import List, Optional

import numpy as np
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from . import config, stt
from .database import SessionLocal
from .models import Transcription

router = APIRouter()
SR = config.SAMPLE_RATE
PREROLL = int(0.5 * SR)


def _save(text: str, language: Optional[str], duration: float) -> dict:
    with SessionLocal() as db:
        row = Transcription(
            text=text, language=language, duration_seconds=round(duration, 2), source="live"
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return {"id": row.id, "created_at": row.created_at.isoformat()}


class Session:
    def __init__(self, ws: WebSocket, language: Optional[str]):
        self.ws = ws
        self.language = language
        self.chunks: List[np.ndarray] = []
        self.length = 0
        self.speech_samples = 0
        self.silence = 0
        self.since_partial = 0
        self.loop = asyncio.get_running_loop()

    def reset(self):
        self.chunks, self.length = [], 0
        self.speech_samples = self.silence = self.since_partial = 0

    def audio(self) -> np.ndarray:
        return np.concatenate(self.chunks) if self.chunks else np.zeros(0, np.float32)

    async def feed(self, pcm: bytes):
        chunk = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
        if chunk.size == 0:
            return
        rms = float(np.sqrt(np.mean(chunk**2)))
        self.chunks.append(chunk)
        self.length += chunk.size

        if rms >= config.SILENCE_RMS:
            self.speech_samples += chunk.size
            self.silence = 0
        else:
            self.silence += chunk.size

        if self.speech_samples == 0:  # still waiting for speech: keep only a short pre-roll
            audio = self.audio()[-PREROLL:]
            self.chunks, self.length = [audio], audio.size
            return

        self.since_partial += chunk.size
        if (
            self.silence >= config.SILENCE_SECONDS * SR
            or self.length >= config.MAX_UTTERANCE_SECONDS * SR
        ):
            await self.finalize()
        elif self.since_partial >= config.PARTIAL_EVERY_SECONDS * SR and self.silence == 0:
            self.since_partial = 0
            text, _ = await self.loop.run_in_executor(
                None, stt.transcribe, self.audio(), self.language, 1
            )
            if text:
                await self.ws.send_json({"type": "partial", "text": text})

    async def finalize(self):
        audio, speech = self.audio(), self.speech_samples
        self.reset()
        if speech < 0.4 * SR:  # too short, likely noise
            await self.ws.send_json({"type": "partial", "text": ""})
            return
        text, lang = await self.loop.run_in_executor(
            None, stt.transcribe, audio, self.language, 5
        )
        if not text:
            await self.ws.send_json({"type": "partial", "text": ""})
            return
        saved = await self.loop.run_in_executor(
            None, _save, text, lang, audio.size / SR
        )
        await self.ws.send_json(
            {"type": "final", "text": text, "language": lang,
             "duration_seconds": round(audio.size / SR, 2), **saved}
        )


@router.websocket("/ws/transcribe")
async def ws_transcribe(ws: WebSocket, lang: str = "auto"):
    await ws.accept()
    session = Session(ws, None if lang == "auto" else lang)
    try:
        while True:
            msg = await ws.receive()
            if msg["type"] == "websocket.disconnect":
                break
            if msg.get("bytes"):
                await session.feed(msg["bytes"])
            elif msg.get("text"):
                data = json.loads(msg["text"])
                if data.get("type") == "stop":
                    await session.finalize()
                    await ws.send_json({"type": "stopped"})
    except WebSocketDisconnect:
        pass
