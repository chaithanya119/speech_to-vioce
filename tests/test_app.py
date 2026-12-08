"""Smoke tests (use SQLite + a stubbed model, so no Postgres / model download needed).
Run:  DATABASE_URL=sqlite:///./test.db PRELOAD_MODEL=false pytest -q
"""
import numpy as np
from fastapi.testclient import TestClient

from app import stt
from app.main import app


def test_crud_and_ws(monkeypatch):
    monkeypatch.setattr(stt, "transcribe", lambda a, l=None, b=1: ("hello नमस्ते world", "hi"))
    with TestClient(app) as c:
        r = c.post("/api/transcriptions", json={"text": "hi there", "language": "en"})
        assert r.status_code == 201
        tid = r.json()["id"]
        assert c.put(f"/api/transcriptions/{tid}", json={"text": "edited"}).json()["text"] == "edited"
        assert c.get("/api/transcriptions?search=edit").json()["total"] >= 1
        assert c.delete(f"/api/transcriptions/{tid}").status_code == 204
        assert c.get(f"/api/transcriptions/{tid}").status_code == 404

        tone = (np.sin(np.linspace(0, 2000, 16000)) * 12000).astype(np.int16).tobytes()
        silence = np.zeros(16000, dtype=np.int16).tobytes()
        with c.websocket_connect("/ws/transcribe?lang=auto") as ws:
            ws.send_bytes(tone)
            ws.send_bytes(silence)
            msgs = []
            while True:
                m = ws.receive_json()
                msgs.append(m)
                if m["type"] == "final":
                    break
        assert "नमस्ते" in msgs[-1]["text"]
        assert c.get("/api/transcriptions").json()["total"] >= 1
