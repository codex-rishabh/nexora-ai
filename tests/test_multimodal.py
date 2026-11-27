import io
import os
import pytest
from PIL import Image
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from core.database import SessionLocal
from backend.main import app
from ai.vision import vision_analyzer
from ai.speech_to_text import stt_service
from ai.text_to_speech import tts_service
from services.multimodal_service import multimodal_service
from services.chat_service import chat_service
from core.exceptions import ValidationError

client = TestClient(app)

@pytest.fixture
def sample_image_bytes():
    """Generates a valid 100x100 red test PNG image in memory."""
    img = Image.new("RGB", (100, 100), color="red")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()

@pytest.fixture
def sample_wav_bytes():
    """Generates minimal valid RIFF WAV audio bytes."""
    header = b"RIFF" + (36).to_bytes(4, "little") + b"WAVEfmt " + (16).to_bytes(4, "little")
    header += (1).to_bytes(2, "little") + (1).to_bytes(2, "little") + (16000).to_bytes(4, "little")
    header += (32000).to_bytes(4, "little") + (2).to_bytes(2, "little") + (16).to_bytes(2, "little")
    header += b"data" + (200).to_bytes(4, "little") + (b"\x00" * 200)
    return header

def test_image_validation(sample_image_bytes):
    """Verify that Pillow image validation passes for valid images and fails for garbage."""
    meta = vision_analyzer.validate_image(sample_image_bytes)
    assert meta["format"] == "png"
    assert meta["size_bytes"] > 0

    with pytest.raises(ValidationError):
        vision_analyzer.validate_image(b"not an image file content")

def test_vision_analyzer_call(sample_image_bytes):
    """Verify vision analyzer responds with analysis or friendly configuration guide."""
    res = vision_analyzer.analyze_image(sample_image_bytes, mime_type="image/png")
    assert isinstance(res, str)
    assert len(res) > 10

def test_stt_validation():
    """Verify STT service validates audio inputs."""
    with pytest.raises(ValidationError):
        stt_service.transcribe_audio(b"too small")

def test_text_to_speech_generation():
    """Verify gTTS generates a valid MP3 file in the storage directory."""
    res = tts_service.synthesize("Hello from NEXORA multimodal testing.")
    assert "filename" in res
    assert "file_path" in res
    assert "media_url" in res
    assert os.path.exists(res["file_path"])
    assert res["file_size"] > 0

def test_multimodal_service_image(sample_image_bytes):
    """Verify MultimodalService processes images and persists messages."""
    db: Session = SessionLocal()
    session_id = "test_mm_session_1"
    try:
        res = multimodal_service.process_image_query(
            db=db,
            session_id=session_id,
            conversation_id=None,
            image_bytes=sample_image_bytes,
            filename="diagram.png",
            prompt="Analyze this diagram",
            tone="empathetic",
            enable_tts=False
        )
        assert "conversation_id" in res
        assert res["user_message"]["modality"] == "image"
        assert len(res["assistant_message"]["content"]) > 0

        # Clean up conversation
        chat_service.delete_conversation(db, res["conversation_id"], session_id)
    finally:
        db.close()

def test_api_multimodal_image_route(sample_image_bytes):
    """Verify POST /api/v1/multimodal/image endpoint."""
    session_id = "api_mm_test_session"
    res = client.post(
        "/api/v1/multimodal/image",
        data={"session_id": session_id, "prompt": "What color is this?"},
        files={"file": ("test.png", sample_image_bytes, "image/png")}
    )
    assert res.status_code == 200
    data = res.json()
    assert "conversation_id" in data
    assert "assistant_message" in data

    # Clean up
    client.delete(f"/api/v1/conversations/{data['conversation_id']}?session_id={session_id}")

def test_api_multimodal_tts_and_serve():
    """Verify POST /api/v1/multimodal/tts and GET /api/v1/multimodal/audio-file/{filename}."""
    tts_res = client.post(
        "/api/v1/multimodal/tts",
        json={"text": "Multimodal audio playback test."}
    )
    assert tts_res.status_code == 200
    tts_data = tts_res.json()
    filename = tts_data["filename"]

    # Now retrieve the audio file
    audio_file_res = client.get(f"/api/v1/multimodal/audio-file/{filename}")
    assert audio_file_res.status_code == 200
    assert audio_file_res.headers["content-type"] == "audio/mpeg"
    assert len(audio_file_res.content) > 0
