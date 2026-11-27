import os
import uuid
import hashlib
from pathlib import Path
from typing import Dict, Any, Optional
from gtts import gTTS

from core.config import settings
from core.exceptions import AIProviderError
from core.logging_config import logger

GENERATED_AUDIO_DIR = Path(settings.GENERATED_DIR) / "audio"
try:
    os.makedirs(GENERATED_AUDIO_DIR, exist_ok=True)
except Exception:
    pass

class TextToSpeechService:
    """Synthesizes text into spoken voice audio files (MP3)."""

    def synthesize(self, text: str, lang: str = "en") -> Dict[str, Any]:
        """Converts text to an MP3 file, caching identical snippets."""
        cleaned_text = text.strip()
        if not cleaned_text:
            raise AIProviderError("Empty text provided for speech synthesis.")

        # Limit text length for TTS to prevent excessive processing
        truncated_text = cleaned_text[:500]

        # Use MD5 hash of text for caching
        text_hash = hashlib.md5(truncated_text.encode("utf-8")).hexdigest()
        filename = f"tts_{text_hash}.mp3"
        file_path = GENERATED_AUDIO_DIR / filename

        if not file_path.exists():
            try:
                tts = gTTS(text=truncated_text, lang=lang, slow=False)
                tts.save(str(file_path))
                logger.info(f"Generated new TTS audio: {filename}")
            except Exception as e:
                logger.error(f"TTS generation error: {e}", exc_info=True)
                raise AIProviderError(f"Text-to-Speech synthesis failed: {str(e)}")

        return {
            "filename": filename,
            "file_path": str(file_path),
            "media_url": f"/api/v1/multimodal/audio-file/{filename}",
            "file_size": file_path.stat().st_size
        }

tts_service = TextToSpeechService()
