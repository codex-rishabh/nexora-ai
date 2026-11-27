import os
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, Form, Query, status
from fastapi.responses import FileResponse
from typing import Optional
from pydantic import BaseModel

from backend.dependencies import DbSession
from services.multimodal_service import multimodal_service
from ai.text_to_speech import tts_service, GENERATED_AUDIO_DIR
from core.exceptions import ResourceNotFoundError

router = APIRouter(prefix="/multimodal", tags=["Multimodal"])

class TTSRequest(BaseModel):
    text: str
    lang: Optional[str] = "en"

@router.post("/image", status_code=status.HTTP_200_OK)
async def process_image(
    db: DbSession,
    file: UploadFile = File(...),
    session_id: str = Form(...),
    conversation_id: Optional[str] = Form(None),
    prompt: Optional[str] = Form("Please analyze and describe this image."),
    tone: Optional[str] = Form("empathetic"),
    enable_tts: Optional[bool] = Form(False)
):
    """Processes an uploaded image with Gemini Vision."""
    image_bytes = await file.read()
    result = multimodal_service.process_image_query(
        db=db,
        session_id=session_id,
        conversation_id=conversation_id,
        image_bytes=image_bytes,
        filename=file.filename,
        prompt=prompt,
        tone=tone,
        enable_tts=enable_tts
    )
    return result

@router.post("/audio", status_code=status.HTTP_200_OK)
async def process_audio(
    db: DbSession,
    file: UploadFile = File(...),
    session_id: str = Form(...),
    conversation_id: Optional[str] = Form(None),
    tone: Optional[str] = Form("empathetic"),
    enable_tts: Optional[bool] = Form(False)
):
    """Transcribes user voice input and returns a conversational response."""
    audio_bytes = await file.read()
    mime = file.content_type or "audio/wav"
    result = multimodal_service.process_audio_query(
        db=db,
        session_id=session_id,
        conversation_id=conversation_id,
        audio_bytes=audio_bytes,
        mime_type=mime,
        tone=tone,
        enable_tts=enable_tts
    )
    return result

@router.post("/tts", status_code=status.HTTP_200_OK)
def text_to_speech(payload: TTSRequest):
    """Converts a text response into downloadable/streamable spoken audio."""
    res = tts_service.synthesize(text=payload.text, lang=payload.lang or "en")
    return res

@router.get("/audio-file/{filename}", tags=["Multimodal"])
def serve_audio_file(filename: str):
    """Serves synthesized speech audio files."""
    file_path = GENERATED_AUDIO_DIR / filename
    if not file_path.exists():
        raise ResourceNotFoundError("Audio file not found")
    return FileResponse(str(file_path), media_type="audio/mpeg", filename=filename)
