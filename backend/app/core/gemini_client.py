from google import genai

from app.core.config import settings


class GeminiClient:
    """One shared Gemini client for embeddings and answer generation."""

    _client: genai.Client | None = None

    @classmethod
    def get(cls) -> genai.Client:
        if cls._client is None:
            cls._client = genai.Client(api_key=settings.gemini_api_key)
        return cls._client
