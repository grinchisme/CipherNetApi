import asyncio
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter()

AUDIO_DIR = Path("media") / "audio"
AUDIO_EXTENSIONS = {
    "audio/mpeg": ".mp3",
    "audio/mp3": ".mp3",
    "audio/mp4": ".m4a",
    "audio/x-m4a": ".m4a",
    "audio/aac": ".aac",
    "audio/ogg": ".ogg",
    "audio/webm": ".webm",
    "audio/wav": ".wav",
    "audio/x-wav": ".wav",
}


@router.post("/audio", status_code=status.HTTP_201_CREATED)
async def upload_audio(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    _ = current_user

    content_type = (file.content_type or "").lower()
    base_type = content_type.split(";")[0].strip()
    if base_type not in AUDIO_EXTENSIONS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid audio file type")

    filename = f"{uuid4().hex}{AUDIO_EXTENSIONS[base_type]}"
    destination = AUDIO_DIR / filename
    destination.parent.mkdir(parents=True, exist_ok=True)

    try:
        content = await file.read()
        if not content:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded audio file is empty")

        await asyncio.to_thread(destination.write_bytes, content)
    finally:
        await file.close()

    return {"url": f"/api/v1/media/audio/{filename}"}
