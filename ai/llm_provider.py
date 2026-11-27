import os
from pathlib import Path
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
from google import genai
from google.genai import types

from core.config import settings, BASE_DIR
from core.logging_config import logger
from core.exceptions import AIProviderError

class BaseLLMProvider(ABC):
    """Abstract interface for LLM providers."""

    @abstractmethod
    def generate_response(
        self,
        messages: List[Dict[str, str]],
        system_instruction: str,
        **kwargs
    ) -> str:
        """Generates a text completion given multi-turn messages and system instructions."""
        pass

    @abstractmethod
    def check_availability(self) -> Dict[str, Any]:
        """Checks if the provider is configured and available."""
        pass


class GeminiProvider(BaseLLMProvider):
    """Google Gemini LLM Provider implementation using the official google-genai SDK."""

    def __init__(self, api_key: Optional[str] = None, model_name: Optional[str] = None):
        self.manual_api_key = api_key
        self.model_name = model_name or settings.GEMINI_MODEL
        self._client: Optional[genai.Client] = None
        self._active_key: Optional[str] = None
        self.get_client()

    def get_client(self) -> Optional[genai.Client]:
        """Dynamically retrieves or re-initializes the Gemini client if the API key is present."""
        # Refresh environment variables from .env
        load_dotenv(str(BASE_DIR / ".env"), override=True)
        self.model_name = os.environ.get("GEMINI_MODEL") or settings.GEMINI_MODEL or "gemini-3.8-flash"
        key = self.manual_api_key or os.environ.get("GEMINI_API_KEY") or settings.GEMINI_API_KEY or ""
        key = key.strip()

        if key and len(key) > 5:
            if self._client is None or self._active_key != key:
                try:
                    self._client = genai.Client(api_key=key)
                    self._active_key = key
                    logger.info(f"Initialized GeminiProvider with model: {self.model_name}")
                except Exception as e:
                    logger.error(f"Failed to initialize Gemini client: {e}")
                    self._client = None
            return self._client
        return None

    @property
    def is_configured(self) -> bool:
        return self.get_client() is not None

    def check_availability(self) -> Dict[str, Any]:
        """Returns the readiness state and capabilities of Gemini."""
        configured = self.is_configured
        return {
            "provider": "Google Gemini",
            "model": self.model_name,
            "configured": configured,
            "capabilities": {
                "text": True,
                "vision": True,
                "audio_transcription": True,
                "rag_grounding": True
            },
            "status": "ready" if configured else "missing_api_key"
        }

    def generate_response(
        self,
        messages: List[Dict[str, str]],
        system_instruction: str,
        **kwargs
    ) -> str:
        """Generates a contextual response from Google Gemini."""
        client = self.get_client()
        if not client:
            logger.warning("Gemini API key is not configured.")
            return (
                "⚠️ **Gemini API Key Required**\n\n"
                "I am ready to assist you, but the `GEMINI_API_KEY` is not yet configured in the environment. "
                "Please add your Google Gemini API key to your `.env` file to enable live responses."
            )

        try:
            # Transform message history into Gemini Content format
            contents = []
            for msg in messages:
                role = "user" if msg.get("role") == "user" else "model"
                content_text = msg.get("content", "")
                if content_text:
                    contents.append(
                        types.Content(
                            role=role,
                            parts=[types.Part.from_text(text=content_text)]
                        )
                    )

            if not contents:
                raise AIProviderError("No message contents provided for generation.")

            config = types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=kwargs.get("temperature", 0.7),
                max_output_tokens=kwargs.get("max_output_tokens", 1024)
            )

            response = client.models.generate_content(
                model=self.model_name,
                contents=contents,
                config=config
            )

            if response and response.text:
                return response.text
            else:
                return "I received your message, but I could not generate a response at this time. Please try rephrasing."

        except Exception as e:
            logger.error(f"Error during Gemini generation: {str(e)}", exc_info=True)
            raise AIProviderError(
                message=f"Gemini API request failed: {str(e)}",
                details={"model": self.model_name}
            )


# Default singleton instance
llm_provider = GeminiProvider()
