import mimetypes
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from app.api.router import api_router
from app.core.config import settings
from app.websocket.manager import WebSocketManager

MEDIA_ROOT = Path("media")
AUDIO_DIR = MEDIA_ROOT / "audio"

mimetypes.add_type("audio/webm", ".webm")
mimetypes.add_type("audio/mp4", ".m4a")
mimetypes.add_type("audio/mpeg", ".mp3")


@asynccontextmanager
async def lifespan(app: FastAPI):
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    app.state.ws_manager = WebSocketManager()
    yield


app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
    lifespan=lifespan,
)

# CORS is required because the frontend and backend run on different local origins in development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/media", StaticFiles(directory=MEDIA_ROOT), name="media")


@app.get("/api/v1/media/audio/{filename}")
async def get_audio(filename: str):
    file_path = AUDIO_DIR / filename

    if not file_path.exists():
        return Response(status_code=404)

    return FileResponse(
        file_path,
        media_type="audio/webm",
    )


app.include_router(api_router, prefix=settings.api_v1_prefix)
