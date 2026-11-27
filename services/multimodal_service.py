import os
import uuid
from pathlib import Path
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from core.config import settings
from core.exceptions import ValidationError
from core.logging_config import logger
from models import Message, Conversation
from ai.vision import vision_analyzer
from ai.speech_to_text import stt_service
from ai.text_to_speech import tts_service
from services.chat_service import chat_service

class MultimodalService:
    def process_image_query(
        self,
        db: Session,
        session_id: str,
        conversation_id: Optional[str],
        image_bytes: bytes,
        filename: str,
        prompt: str = "Please describe and analyze this image.",
        tone: str = "empathetic",
        enable_tts: bool = False
    ) -> Dict[str, Any]:
        """Validates image, processes vision analysis with Gemini, and records conversational turn."""
        # 1. Resolve or create conversation
        if conversation_id:
            conv = chat_service.get_conversation_by_id(db, conversation_id, session_id)
        else:
            conv = chat_service.create_conversation(db, session_id, title=f"Image: {filename[:25]}")

        # 2. Save image file to storage
        session_media_dir = Path(settings.UPLOAD_DIR) / session_id / "images"
        os.makedirs(session_media_dir, exist_ok=True)
        safe_name = f"{uuid.uuid4().hex[:8]}_{filename}"
        img_path = session_media_dir / safe_name
        with open(img_path, "wb") as f:
            f.write(image_bytes)

        # 3. Analyze image
        analysis = vision_analyzer.analyze_image(
            image_bytes=image_bytes,
            prompt=prompt
        )

        # 4. Save user message with image modality
        user_msg = Message(
            conversation_id=conv.id,
            role="user",
            content=prompt,
            modality="image",
            metadata_payload={"filename": filename, "storage_path": str(img_path)}
        )
        db.add(user_msg)

        # 5. Save assistant message
        tts_info = None
        if enable_tts:
            try:
                tts_info = tts_service.synthesize(analysis)
            except Exception as e:
                logger.warning(f"TTS synthesis skipped: {e}")

        meta = {"modality": "vision_analysis", "model": vision_analyzer.model_name}
        if tts_info:
            meta["audio_reply"] = tts_info

        assistant_msg = Message(
            conversation_id=conv.id,
            role="assistant",
            content=analysis,
            modality="text",
            metadata_payload=meta
        )
        db.add(assistant_msg)
        conv.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(user_msg)
        db.refresh(assistant_msg)

        return {
            "conversation_id": conv.id,
            "user_message": user_msg.to_dict(),
            "assistant_message": assistant_msg.to_dict(),
            "audio_url": tts_info["media_url"] if tts_info else None
        }

    def process_audio_query(
        self,
        db: Session,
        session_id: str,
        conversation_id: Optional[str],
        audio_bytes: bytes,
        mime_type: str = "audio/wav",
        tone: str = "empathetic",
        enable_tts: bool = False
    ) -> Dict[str, Any]:
        """Transcribes user voice input and routes through chat processing."""
        # 1. Transcribe audio to text
        transcript = stt_service.transcribe_audio(audio_bytes=audio_bytes, mime_type=mime_type)
        logger.info(f"Transcribed audio query: '{transcript[:60]}...'")

        # 2. Process query through standard chat service
        result = chat_service.send_message(
            db=db,
            session_id=session_id,
            conversation_id=conversation_id,
            content=transcript,
            modality="audio",
            tone=tone,
            metadata_payload={"original_modality": "audio", "mime_type": mime_type}
        )

        # 3. Generate TTS voice response if enabled
        audio_url = None
        if enable_tts:
            try:
                tts_res = tts_service.synthesize(result["assistant_message"]["content"])
                audio_url = tts_res["media_url"]
            except Exception as e:
                logger.warning(f"Voice generation skipped: {e}")

        result["audio_url"] = audio_url
        result["transcript"] = transcript
        return result

multimodal_service = MultimodalService()
