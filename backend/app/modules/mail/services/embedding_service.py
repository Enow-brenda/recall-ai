"""Embeds text with the Gemini API.

Model and size MUST match the vector columns (Vector(EMBEDDING_DIMENSION)).

Guarantees:
- Never raises: a failed batch yields None placeholders, so sync and search
  keep going (an email without an embedding is just not searchable yet).
- Rate-limit safe: at most BATCH_SIZE texts per call, a pause after each
  batch, and backoff retries on 429/5xx.
- Each text is cut to MAX_INPUT_CHARS; empty texts embed to None.
"""
import enum
import logging
import time
from collections.abc import Sequence

from google.genai import types
from google.genai.errors import APIError

from app.core.gemini_client import GeminiClient
from app.modules.mail.models.email import EMBEDDING_DIMENSION

logger = logging.getLogger(__name__)

EMBEDDING_MODEL = "gemini-embedding-001"
MAX_INPUT_CHARS = 6000
BATCH_SIZE = 5
BATCH_COOLDOWN_SECONDS = 2.0
MAX_RETRIES = 5
RETRYABLE_STATUS_CODES = {429, 500, 503, 504}


class EmbeddingTask(str, enum.Enum):
    DOCUMENT = "RETRIEVAL_DOCUMENT"  # stored emails and attachments
    QUERY = "RETRIEVAL_QUERY"        # a user's question


class EmbeddingService:
    def embedTexts(self, texts: Sequence[str | None], task: EmbeddingTask = EmbeddingTask.DOCUMENT) -> list[list[float] | None]:
        payloads = [self._normalize(text) for text in texts]
        results: list[list[float] | None] = []

        for start in range(0, len(payloads), BATCH_SIZE):
            chunk = payloads[start : start + BATCH_SIZE]
            valid = [text for text in chunk if text is not None]
            if not valid:
                results.extend([None] * len(chunk))
                continue

            vectors = self._embedBatch(valid, task, start // BATCH_SIZE)
            cursor = 0
            for item in chunk:
                if item is None:
                    results.append(None)
                else:
                    results.append(vectors[cursor] if cursor < len(vectors) else None)
                    cursor += 1
            time.sleep(BATCH_COOLDOWN_SECONDS)

        return results

    def embedText(self, text: str | None, task: EmbeddingTask = EmbeddingTask.DOCUMENT) -> list[float] | None:
        return self.embedTexts([text], task)[0]

    def _embedBatch(self, texts: list[str], task: EmbeddingTask, batchNumber: int) -> list[list[float] | None]:
        for attempt in range(MAX_RETRIES + 1):
            try:
                response = GeminiClient.get().models.embed_content(
                    model=EMBEDDING_MODEL,
                    contents=texts,
                    config=types.EmbedContentConfig(task_type=task.value, output_dimensionality=EMBEDDING_DIMENSION),
                )
                return [list(embedding.values) or None for embedding in response.embeddings]
            except APIError as exc:
                if exc.code in RETRYABLE_STATUS_CODES and attempt < MAX_RETRIES:
                    time.sleep(1 + attempt * 2)  # 1s, 3s, 5s, 7s, 9s
                    continue
                logger.error("Embedding batch %d failed: %s", batchNumber, exc)
                return []
        return []

    @staticmethod
    def _normalize(text: str | None) -> str | None:
        if not text or not text.strip():
            return None
        return text[:MAX_INPUT_CHARS]
