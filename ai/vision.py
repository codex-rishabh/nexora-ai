import io
import os
from pathlib import Path
from typing import Optional, Dict, Any
from dotenv import load_dotenv
from PIL import Image
from google import genai
from google.genai import types

from core.config import settings, BASE_DIR
from core.exceptions import ValidationError, AIProviderError
from core.logging_config import logger
from ai.prompt_templates import build_system_instruction

class VisionAnalyzer:
    """Processes images using Pillow verification and Google Gemini Vision."""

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
                    logger.info("Initialized Gemini client for vision.")
                except Exception as e:
                    logger.error(f"Failed to initialize Gemini client for vision: {e}")
                    self._client = None
            return self._client
        return None

    def validate_image(self, image_bytes: bytes) -> Dict[str, Any]:
        """Validates that bytes represent a valid, safe image."""
        try:
            img = Image.open(io.BytesIO(image_bytes))
            img.verify()  # Verify integrity
            img_format = img.format.lower() if img.format else "unknown"
            if img_format not in ("jpeg", "png", "webp", "jpg"):
                raise ValidationError(f"Unsupported image format: {img_format}. Allowed: JPG, PNG, WEBP.")
            return {
                "format": img_format,
                "size_bytes": len(image_bytes)
            }
        except Exception as e:
            raise ValidationError(f"Invalid or corrupted image: {str(e)}")

    def analyze_image(
        self,
        image_bytes: bytes,
        mime_type: str = "image/jpeg",
        prompt: str = "Please describe and analyze this image in detail.",
        system_instruction: Optional[str] = None
    ) -> str:
        """Analyzes image content using Gemini Vision."""
        # 1. Verification
        self.validate_image(image_bytes)

        if not system_instruction:
            system_instruction = build_system_instruction(
                tone="empathetic",
                additional_context="You are analyzing an uploaded user image. Provide thoughtful visual insight."
            )

        # 2. Check client availability
        client = self.get_client()
        if not client:
            logger.warning("Gemini API key is not configured for Vision analysis.")
            return (
                "🖼️ **Image Received & Verified**\n\n"
                "I have verified the format and integrity of your image. To enable live visual question answering and deep OCR analysis, please configure your `GEMINI_API_KEY` in the `.env` file."
            )

        try:
            # 3. Build multimodal payload
            image_part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
            text_part = types.Part.from_text(text=prompt)

            contents = [
                types.Content(
                    role="user",
                    parts=[image_part, text_part]
                )
            ]

            config = types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.4
            )

            response = client.models.generate_content(
                model=self.model_name,
                contents=contents,
                config=config
            )

            if response and response.text:
                return response.text
            return "I inspected the image, but could not produce a descriptive summary. Please try with another prompt."

        except Exception as e:
            logger.error(f"Gemini Vision call failed: {e}", exc_info=True)
            raise AIProviderError(f"Image analysis error: {str(e)}")

vision_analyzer = VisionAnalyzer()
