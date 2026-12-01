import re
import uuid

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import QuotaExceededError
from app.modules.accounts.repositories.connected_account_repository import ConnectedAccountRepository
from app.modules.accounts.models.provider import ProviderKey
from app.modules.chat.dto.chat_message_dto import ChatMessageDto, ChatRequestDto, ChatResponseDto
from app.modules.chat.dto.conversation_dto import ConversationDto
from app.modules.chat.dto.source_dto import SourceDto, SourceType
from app.modules.chat.models.message import Message
from app.modules.chat.services.conversation_service import ConversationService
from app.modules.chat.services.llm_service import LlmQuotaLimitedError, LlmService, LlmSource
from app.modules.chat.services.search_service import SearchHit, SearchService
from app.modules.mail.models.email import Email
from app.modules.users.models.user import User
from app.modules.users.services.usage_service import UsageService

CITATION_PATTERN = re.compile(r"\[(\d+)\]")
SNIPPET_CHARS = 300
SOURCES_FOR_PROMPT = 5
HISTORY_TURNS = 10
FALLBACK_SOURCE_COUNT = 2  # cards shown when the model cites nothing
GMAIL_MESSAGE_URL = "https://mail.google.com/mail/u/0/#all/{external_id}"

SMALL_TALK_REPLY = "Hi! I can search your connected inbox — try a sender, topic, or date-range question."
NOT_FOUND_REPLY = "I couldn't find anything about that in your connected accounts."
QUOTA_REPLY = "I've reached my daily AI limit — please try again tomorrow."
FAILURE_REPLY = "I couldn't generate an answer just now — please try again in a moment."

PUNCTUATION_PATTERN = re.compile(r"[^a-z0-9\s]")
MAX_GREETING_WORDS = 2
SINGLE_WORD_GREETINGS = {
    "hi", "hello", "hey", "heya", "hiya", "hola", "yo", "sup", "howdy",
    "hru", "ty", "thanks", "bye", "goodbye", "goodnight", "ok", "okay",
}
PHRASE_GREETINGS = {
    "what s up", "whats up", "how are you", "how are u", "how r u", "how do u do",
    "how do you do", "good morning", "good afternoon", "good evening", "good night",
    "thank you", "hey there", "hi there", "hello there", "hope u are well",
    "how s it going", "how is it going",
}


class ChatService:
    """Answers one question: search the inbox, ask the model, cite the sources."""

    def __init__(self, session: Session):
        self.session = session
        self.conversations = ConversationService(session)
        self.search = SearchService(session)
        self.llm = LlmService()
        self.usage = UsageService(session)
        self.accounts = ConnectedAccountRepository(session)

    def handleQuestion(self, user: User, request: ChatRequestDto) -> ChatResponseDto:
        conversation = self.conversations.getOrCreate(user.id, request.conversation_id)
        try:
            self.conversations.addUserMessage(conversation, request.message)
        except Exception:
            self.session.rollback()
            raise QuotaExceededError("Failed to record your message. Please try again.") from None

        answerText, sources, answered = self._buildAnswer(user, conversation, request)

        try:
            reply = self.conversations.addAssistantMessage(conversation, answerText, sources)
        except Exception:
            self.session.rollback()
            raise QuotaExceededError("Server is saturated. Please try again later.") from None

        # Charge the quota only when a real answer was produced and stored.
        if answered:
            self.usage.recordQuestion(user)

        return ChatResponseDto(conversation=ConversationDto.fromModel(conversation), message=ChatMessageDto.fromModel(reply))

    def _buildAnswer(self, user: User, conversation, request: ChatRequestDto) -> tuple[str, list[SourceDto], bool]:
        if self.isSmallTalk(request.message):
            return SMALL_TALK_REPLY, [], False

        history: list[Message] = self.conversations.recentMessages(conversation, HISTORY_TURNS)[:-1]  # without this question
        query = self.llm.rewriteQuery(history, request.message)
        hits = self.search.search(
            user.id,
            query,
            accountIds=request.account_ids,
            limit=SOURCES_FOR_PROMPT,
            minSimilarity=settings.search_min_similarity,
        )
        if not hits:
            return NOT_FOUND_REPLY, [], False

        try:
            answerText = self.llm.answer(request.message, [self._toLlmSource(hit) for hit in hits])
        except LlmQuotaLimitedError:
            return QUOTA_REPLY, [], False
        except Exception:
            return FAILURE_REPLY, [], False

        if not answerText or not answerText.strip():
            return FAILURE_REPLY, [], False
        return answerText, self._citedSources(user.id, answerText, hits), True

    @staticmethod
    def isSmallTalk(message: str) -> bool:
        """Greetings and small talk get a fixed reply: no search, no model call, no quota."""
        text = (message or "").strip().lower()
        if not text:
            return True
        words = [word for word in PUNCTUATION_PATTERN.sub(" ", text).split() if word]
        if " ".join(words) in PHRASE_GREETINGS:
            return True
        return len(words) <= MAX_GREETING_WORDS and set(words) <= SINGLE_WORD_GREETINGS

    @staticmethod
    def _toLlmSource(hit: SearchHit) -> LlmSource:
        email = hit.email
        text = hit.attachment.extracted_text if hit.attachment else email.raw_body
        return LlmSource(
            subject=email.subject,
            sender=email.sender,
            sentAt=email.sent_at.isoformat() if email.sent_at else "",
            snippet=" ".join((text or "")[:SNIPPET_CHARS].split()),
        )

    def _citedSources(self, userId: uuid.UUID, answerText: str, hits: list[SearchHit]) -> list[SourceDto]:
        cited = self._citedIndexes(answerText, len(hits))
        indexes = cited or list(range(min(FALLBACK_SOURCE_COUNT, len(hits))))
        accounts = {account.id: account for account in self.accounts.listForUser(userId)}

        sources: list[SourceDto] = []
        for index in indexes:
            hit = hits[index]
            email = hit.email
            account = accounts.get(email.account_id)
            isAttachment = hit.type == SourceType.ATTACHMENT
            text = hit.attachment.extracted_text if isAttachment else email.raw_body
            sources.append(
                SourceDto(
                    type=hit.type,
                    ref_id=hit.attachment.id if isAttachment else email.id,
                    account_label=account.display_label if account else None,
                    subject=email.subject,
                    sender=email.sender,
                    snippet=(text or "")[:SNIPPET_CHARS],
                    url=self._sourceUrl(account.provider.key if account else None, email),
                )
            )
        return sources

    @staticmethod
    def _citedIndexes(answerText: str, hitCount: int) -> list[int]:
        """Zero-based hit indexes in order of first citation."""
        ordered: list[int] = []
        for match in CITATION_PATTERN.findall(answerText):
            number = int(match)
            if 1 <= number <= hitCount and number - 1 not in ordered:
                ordered.append(number - 1)
        return ordered

    @staticmethod
    def _sourceUrl(providerKey: str | None, email: Email) -> str | None:
        if providerKey == ProviderKey.GMAIL.value and email.external_id:
            return GMAIL_MESSAGE_URL.format(external_id=email.external_id)
        return None
