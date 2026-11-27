import os
import hashlib
import numpy as np
from abc import ABC, abstractmethod
from typing import List, Optional
from google import genai

from core.config import settings
from core.logging_config import logger

class BaseEmbeddingProvider(ABC):
    """Abstract embedding provider interface."""
    @abstractmethod
    def embed_text(self, text: str) -> List[float]:
        pass

    @abstractmethod
    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        pass


class GeminiEmbeddingProvider(BaseEmbeddingProvider):
    """Uses Google Gemini embedding API with graceful fallback."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.GEMINI_API_KEY or os.environ.get("GEMINI_API_KEY", "")
        self.model = "gemini-embedding-001"
        self._fallback_provider = LocalEmbeddingProvider()
        self._client = None
        if self.api_key:
            try:
                self._client = genai.Client(api_key=self.api_key)
            except Exception as e:
                logger.error(f"Failed to initialize Gemini embedding client: {e}")

    def embed_text(self, text: str) -> List[float]:
        if not self._client:
            return self._fallback_provider.embed_text(text)
        try:
            response = self._client.models.embed_content(
                model=self.model,
                contents=text
            )
            if hasattr(response, "embeddings") and response.embeddings:
                return response.embeddings[0].values
            elif hasattr(response, "embedding") and response.embedding:
                return response.embedding.values
            return self._fallback_provider.embed_text(text)
        except Exception as e:
            logger.warning(f"Gemini embedding call failed ({e}); falling back to local embedding.")
            return self._fallback_provider.embed_text(text)

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return [self.embed_text(t) for t in texts]


class LocalEmbeddingProvider(BaseEmbeddingProvider):
    """Lightweight deterministic vectorizer producing normalized 256-dim embeddings."""

    def __init__(self, dimension: int = 256):
        self.dim = dimension

    def embed_text(self, text: str) -> List[float]:
        # Tokenize words and compute term frequency + character n-gram distribution
        tokens = [w.lower().strip() for w in text.split() if w.strip()]
        vec = np.zeros(self.dim, dtype=np.float32)

        for token in tokens:
            idx = int(hashlib.md5(token.encode("utf-8")).hexdigest(), 16) % self.dim
            vec[idx] += 1.0

        # Sub-word char 3-grams
        cleaned = text.lower().replace(" ", "")
        for i in range(len(cleaned) - 2):
            trigram = cleaned[i:i+3]
            idx = int(hashlib.sha256(trigram.encode("utf-8")).hexdigest(), 16) % self.dim
            vec[idx] += 0.5

        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
        return vec.tolist()

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return [self.embed_text(t) for t in texts]


def get_embedding_provider() -> BaseEmbeddingProvider:
    """Returns GeminiEmbeddingProvider if API key is set, otherwise LocalEmbeddingProvider."""
    api_key = settings.GEMINI_API_KEY or os.environ.get("GEMINI_API_KEY", "")
    if api_key and len(api_key.strip()) > 5:
        try:
            return GeminiEmbeddingProvider(api_key=api_key)
        except Exception:
            pass
    return LocalEmbeddingProvider()
