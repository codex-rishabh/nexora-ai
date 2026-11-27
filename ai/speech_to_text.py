import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv
from google import genai
from google.genai import types

from core.config import settings, BASE_DIR
from core.exceptions import ValidationError, AIProviderError
from core.logging_config import logger

class SpeechToTextService:
    """Transcribes spoken audio into text using Google Gemini native audio capabilities."""

    def __init__(self, api_key: Optional[str] = None, model_name: Optional[str] = None):
        self.manual_api_key = api_key
        self.model_name = model_name or settings.GEMINI_MODEL
        self._client: Optional[genai.Client] = None
        self._active_key: Optional[str] = None
        self.get_client()

    def get_client(self) -> Optional[genai.Client]:
        load_dotenv(str(BASE_DIR / ".env"), override=True)
        self.model_name = os.environ.get("GEMINI_MODEL") or settings.GEMINI_MODEL or "gemini-3.8-flash"
        key = self.manual_api_key or os.environ.get("GEMINI_API_KEY") or settings.GEMINI_API_KEY or ""
        key = key.strip()
        if key and len(key) > 5:
            if self._client is None or self._active_key != key:
                try:
                    self._client = genai.Client(api_key=key)
                    self._active_key = key
                    logger.info("Initialized Gemini STT client.")
                except Exception as e:
                    logger.error(f"Failed to initialize Gemini STT client: {e}")
                    self._client = None
            return self._client
        return None

    def transcribe_audio(
        self,
        audio_bytes: bytes,
        mime_type: str = "audio/wav"
    ) -> str:
        """Converts audio stream into transcript text."""
        if not audio_bytes or len(audio_bytes) < 100:
            raise ValidationError("Audio file is empty or corrupted.")

        client = self.get_client()
        if not client:
            logger.warning("Gemini API key not configured for STT.")
            return "Audio note received. (Configure GEMINI_API_KEY in .env for live speech transcription)."

        try:
            audio_part = types.Part.from_bytes(data=audio_bytes, mime_type=mime_type)
            prompt_part = types.Part.from_text(
                text="Please provide a clean, accurate transcription of the spoken words in this audio. "
                     "Return only the transcribed text without conversational filler or introductions."
            )

            contents = [
                types.Content(
                    role="user",
                    parts=[audio_part, prompt_part]
                )
            ]

            response = client.models.generate_content(
                model=self.model_name,
                contents=contents
            )

            if response and response.text:
                return response.text.strip()
            return "Could not transcribe spoken content from the provided audio."

        except Exception as e:
            logger.error(f"Error during audio transcription: {e}", exc_info=True)
            raise AIProviderError(f"Speech transcription failed: {str(e)}")

stt_service = SpeechToTextService()
