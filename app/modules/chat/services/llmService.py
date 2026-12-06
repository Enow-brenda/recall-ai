"""Query rewriting and cited answers.

Provider order: OpenRouter (when OPENROUTER_API_KEY is set) then Gemini as the
final fallback. Gemini tries PRIMARY_MODEL, then FALLBACK_MODELS when a model
is unavailable or hits its daily quota (429). Embeddings always use Gemini.
"""
import enum
import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

import httpx

from app.core.config import settings
from app.core.geminiClient import GeminiClient
from app.modules.chat.models.message import Message

logger = logging.getLogger(__name__)

PRIMARY_MODEL = "gemini-3.6-flash"
FALLBACK_MODELS = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]
GEMINI_MODEL_PREFIX = "models/gemini-"
REWRITE_TEMPERATURE = 0.0
ANSWER_TEMPERATURE = 0.2
OPENROUTER_TIMEOUT_SECONDS = 60.0
QUOTA_STATUS_CODES = {402, 429}
QUOTA_ERROR_MARKERS = ("429", "RESOURCE_EXHAUSTED")
ERROR_DETAIL_CHARS = 300

OPENROUTER_SYSTEM_PROMPT = (
    "You are Recall, an assistant that answers strictly from the "
    "user's own emails using the provided sources. Never invent details."
)


class LlmProvider(str, enum.Enum):
    AUTO = "auto"
    GEMINI = "gemini"
    OPENROUTER = "openrouter"


class LlmQuotaLimitedError(Exception):
    """The AI provider's quota or rate limit is exhausted."""


class LlmGenerationFailedError(Exception):
    """Generation failed for another reason (API, network, parsing)."""


@dataclass
class LlmSource:
    """One numbered source given to the model."""

    subject: str | None
    sender: str | None
    sentAt: str
    snippet: str


@dataclass
class LlmAttachment:
    """A file the user attached. Images and PDFs go to the model as bytes, others as text."""

    filename: str
    mimeType: str
    data: bytes | None = None
    text: str | None = None


@dataclass
class _Media:
    data: bytes
    mimeType: str


@dataclass
class _Prompt:
    text: str
    media: list[_Media] = field(default_factory=list)


TRANSCRIBE_PROMPT = (
    "Transcribe this voice message exactly as spoken, in its original language. "
    "Reply with ONLY the transcript, no quotes or notes. If nothing is said, reply with nothing."
)
ATTACHMENT_TEXT_CHARS = 6000
DIGEST_MIN_POINTS = 2
DIGEST_MAX_POINTS = 5


class LlmService:
    _availableModels: list[str] | None = None

    def __init__(self):
        # Tokens the providers reported for this service's calls; see LlmUsageRepository.record.
        self.tokensUsed = 0

    def rewriteQuery(self, history: Sequence[Message], followUp: str) -> str:
        """Turn a follow-up into a standalone search query. Unchanged when there is no history."""
        question = (followUp or "").strip()
        if not history:
            return question
        transcript = "\n".join(f"{message.direction.value}: {message.content}" for message in history)
        prompt = (
            "You rewrite a user's follow-up into a standalone search query over "
            "their email archive. Use the chat history only to resolve missing "
            "context (pronouns, implicit subjects); say nothing that isn't in the "
            "history. Reply with ONLY the rewritten query.\n\n"
            f"History:\n{transcript}\n\n"
            f"Follow-up: {question}\n\n"
            "Rewritten query:"
        )
        try:
            return self._generate(prompt, REWRITE_TEMPERATURE) or question
        except Exception:
            return question

    def answer(self, question: str, sources: Sequence[LlmSource], attachments: Sequence[LlmAttachment] = ()) -> str:
        """Cited answer over numbered sources [1..n] and any attached files. Empty when there is neither."""
        if not sources and not attachments:
            return ""
        if attachments:
            return self._answerWithAttachments(question, sources, attachments)
        blocks = [
            f"[{number}] From: {source.sender or 'unknown'} | "
            f"Subject: {source.subject or '(no subject)'} | "
            f"Date: {source.sentAt or 'n/a'}\n"
            f"    {source.snippet}"
            for number, source in enumerate(sources, start=1)
        ]
        prompt = (
            "You are Recall, an email-search assistant that answers only from the "
            "user's own emails — not a general chatbot.\n"
            "Rules:\n"
            "- Only use the numbered sources below; never invent details.\n"
            "- Never introduce yourself, and don't chit-chat: for greetings or "
            "off-topic messages reply with one short neutral sentence and no [n] "
            "citations.\n"
            "- Cite each fact with its matching [n] marker at the end of the "
            "sentence it supports.\n"
            "- If the answer is not in the sources, say you couldn't find it in "
            "their email history.\n"
            "- Answer in a few short paragraphs.\n\n"
            f"Sources:\n{chr(10).join(blocks)}\n\n"
            f"Question: {question}\n\n"
            "Answer:"
        )
        return self._generate(prompt, ANSWER_TEMPERATURE)

    def _answerWithAttachments(
        self, question: str, sources: Sequence[LlmSource], attachments: Sequence[LlmAttachment]
    ) -> str:
        media: list[_Media] = []
        fileBlocks: list[str] = []
        for attachment in attachments:
            if attachment.data is not None:
                media.append(_Media(attachment.data, attachment.mimeType))
                fileBlocks.append(f"- {attachment.filename} (included below)")
            else:
                body = (attachment.text or "(no readable text)")[:ATTACHMENT_TEXT_CHARS]
                fileBlocks.append(f"- {attachment.filename}:\n\"\"\"\n{body}\n\"\"\"")
        sourceBlocks = [
            f"[{number}] From: {source.sender or 'unknown'} | "
            f"Subject: {source.subject or '(no subject)'} | "
            f"Date: {source.sentAt or 'n/a'}\n"
            f"    {source.snippet}"
            for number, source in enumerate(sources, start=1)
        ]
        prompt = (
            "You are Recall, an assistant over the user's own emails. The user attached "
            "files to their question.\n"
            "Rules:\n"
            "- Use the attached files to answer: read, describe or summarise them as asked.\n"
            "- When email sources are given and relevant, connect the files to them and cite "
            "each email fact with its [n] marker. Never invent email details.\n"
            "- Never introduce yourself. Answer in a few short paragraphs.\n\n"
            f"Attached files:\n{chr(10).join(fileBlocks)}\n\n"
            f"Email sources:\n{chr(10).join(sourceBlocks) if sourceBlocks else '(none matched)'}\n\n"
            f"Question: {question}\n\n"
            "Answer:"
        )
        return self._generate(_Prompt(prompt, media), ANSWER_TEMPERATURE)

    def summarizeDigest(self, sources: Sequence[LlmSource]) -> str:
        """A few plain-text bullet lines on what in today's mail needs the user. Empty without sources."""
        if not sources:
            return ""
        blocks = [
            f"- From: {source.sender or 'unknown'} | Subject: {source.subject or '(no subject)'}\n    {source.snippet}"
            for source in sources
        ]
        prompt = (
            "You write the daily email digest for Recall, an assistant over the user's own inbox.\n"
            "Rules:\n"
            f"- Write {DIGEST_MIN_POINTS} to {DIGEST_MAX_POINTS} short lines, each starting with \"• \", "
            "on what needs the user's attention or action (replies, deadlines, payments, meetings).\n"
            "- Name the sender or subject so each line can be found. Never invent details.\n"
            "- Plain text only: no markdown, no headings, no introduction.\n\n"
            f"Today's emails:\n{chr(10).join(blocks)}\n\n"
            "Digest:"
        )
        return self._generate(prompt, ANSWER_TEMPERATURE).strip()

    def transcribe(self, audio: bytes, mimeType: str) -> str:
        """Speech to text for voice input (Gemini only: it accepts audio)."""
        return self._geminiGenerate(_Prompt(TRANSCRIBE_PROMPT, [_Media(audio, mimeType)]), REWRITE_TEMPERATURE).strip()

    # ---- provider chain ----

    def _generate(self, prompt: "str | _Prompt", temperature: float) -> str:
        lastError: Exception | None = None
        if isinstance(prompt, str):
            prompt = _Prompt(prompt)
        # Only Gemini is given images and documents.
        chain = [self._geminiGenerate] if prompt.media else self._generationChain()
        for generator in chain:
            try:
                return generator(prompt, temperature)
            except Exception as exc:
                lastError = exc
                logger.warning("%s failed (%s); trying next provider", generator.__name__, exc)
        raise lastError or LlmGenerationFailedError("No LLM provider configured")

    def _generationChain(self) -> list[Callable[["_Prompt", float], str]]:
        chain: list[Callable[[_Prompt, float], str]] = []
        if self._preferOpenRouter():
            chain.append(self._openRouterChat)
        chain.append(self._geminiGenerate)
        return chain

    @staticmethod
    def _preferOpenRouter() -> bool:
        mode = settings.llm_provider
        if mode == LlmProvider.GEMINI.value:
            return False
        if mode == LlmProvider.OPENROUTER.value:
            return True
        return bool(settings.openrouter_api_key)

    def _openRouterChat(self, prompt: _Prompt, temperature: float) -> str:
        if not settings.openrouter_api_key:
            raise LlmGenerationFailedError("OpenRouter is not configured (set OPENROUTER_API_KEY)")
        response = httpx.post(
            f"{settings.openrouter_base_url.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {settings.openrouter_api_key}", "Content-Type": "application/json"},
            json={
                "model": settings.openrouter_model,
                "messages": [
                    {"role": "system", "content": OPENROUTER_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt.text},
                ],
                "temperature": temperature,
                "stream": False,
            },
            timeout=OPENROUTER_TIMEOUT_SECONDS,
        )
        if response.status_code >= 400:
            detail = response.text[:ERROR_DETAIL_CHARS]
            if response.status_code in QUOTA_STATUS_CODES:
                raise LlmQuotaLimitedError(f"OpenRouter {response.status_code}: {detail}")
            raise LlmGenerationFailedError(f"OpenRouter {response.status_code}: {detail}")
        try:
            body = response.json()
            self.tokensUsed += int((body.get("usage") or {}).get("total_tokens") or 0)
            return body["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError, ValueError, AttributeError):
            return ""

    def _geminiGenerate(self, prompt: _Prompt, temperature: float) -> str:
        """Try each Gemini model in turn; a quota error moves to the next one."""
        lastError: Exception | None = None
        contents = self._geminiContents(prompt)
        for model in self._modelsToTry():
            try:
                response = GeminiClient.get().models.generate_content(
                    model=model, contents=contents, config={"temperature": temperature}
                )
                usage = getattr(response, "usage_metadata", None)
                self.tokensUsed += int(getattr(usage, "total_token_count", 0) or 0)
                return getattr(response, "text", "") or ""
            except Exception as exc:
                lastError = exc
                logger.warning("Gemini generation failed on %s: %s", model, exc)
                if not self._isQuotaError(exc):
                    break  # another model won't fix a non-quota failure
        if lastError is not None and self._isQuotaError(lastError):
            raise LlmQuotaLimitedError(f"AI quota exhausted: {lastError}") from lastError
        raise LlmGenerationFailedError(f"Gemini generation failed: {lastError}") from lastError

    @staticmethod
    def _geminiContents(prompt: _Prompt):
        if not prompt.media:
            return prompt.text
        from google.genai import types

        return [prompt.text, *(types.Part.from_bytes(data=item.data, mime_type=item.mimeType) for item in prompt.media)]

    @classmethod
    def _modelsToTry(cls) -> list[str]:
        if cls._availableModels is None:
            try:
                cls._availableModels = [
                    model.name for model in GeminiClient.get().models.list() if model.name.startswith(GEMINI_MODEL_PREFIX)
                ]
            except Exception:
                cls._availableModels = []
        ordered = [name for name in [PRIMARY_MODEL, *FALLBACK_MODELS] if f"models/{name}" in cls._availableModels]
        return ordered or [PRIMARY_MODEL]

    @staticmethod
    def _isQuotaError(exc: Exception) -> bool:
        status = getattr(exc, "status_code", None) or getattr(exc, "code", None)
        if status == 429:
            return True
        return any(marker in str(exc) for marker in QUOTA_ERROR_MARKERS)
