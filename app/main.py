import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from . import config, stt
from .database import init_db
from .routes import router as api_router
from .ws import router as ws_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    if config.PRELOAD_MODEL:
        threading.Thread(target=stt.get_model, daemon=True).start()
    yield


app = FastAPI(title="Speech to Text", lifespan=lifespan)
app.include_router(api_router)
app.include_router(ws_router)
app.mount(
    "/", StaticFiles(directory=Path(__file__).parent / "static", html=True), name="static"
)
