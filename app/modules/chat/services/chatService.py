import re
import uuid
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import InvalidRequestError, QuotaExceededError
from app.modules.accounts.models.connectedAccount import MAX_SYNC_MONTHS, SYNC_MONTHS_STEP
from app.modules.accounts.repositories.connectedAccountRepository import ConnectedAccountRepository
from app.modules.chat.dto.chatMessageDto import ChatMessageDto, ChatRequestDto, ChatResponseDto, EditMessageDto
from app.modules.chat.dto.conversationDto import ConversationDto
from app.modules.chat.dto.sourceDto import SourceDto, SourceType
from app.modules.chat.models.chatUpload import ChatUpload
from app.modules.chat.models.conversation import Conversation
from app.modules.chat.models.llmUsage import LlmPurpose
from app.modules.chat.models.message import Message
from app.modules.chat.repositories.llmUsageRepository import LlmUsageRepository
from app.modules.chat.services.chatCommandService import ChatCommandService
from app.modules.chat.services.chatUploadService import ChatUploadService
from app.modules.chat.services.conversationService import ConversationService
from app.modules.chat.services.llmService import LlmAttachment, LlmQuotaLimitedError, LlmService, LlmSource
from app.modules.chat.services.searchService import SearchHit, SearchService
from app.modules.mail.models.email import Email
from app.modules.mail.services.emailViewService import gmailMessageUrl
from app.modules.users.models.user import User
from app.modules.users.services.usageService import UsageService

CITATION_PATTERN = re.compile(r"\[(\d+)\]")
SNIPPET_CHARS = 300
SOURCES_FOR_PROMPT = 5
HISTORY_TURNS = 10
FALLBACK_SOURCE_COUNT = 2  # cards shown when the model cites nothing

SMALL_TALK_REPLY = "Hi! I can search your connected inbox — try a sender, topic, or date-range question."
NOT_FOUND_REPLY = "I couldn't find anything about that in your connected accounts."
NOT_FOUND_IN_WINDOW_REPLY = "I couldn't find anything about that in the last {period} of your mail."
SYNC_OFFER_REPLY = (
    "I couldn't find anything about that in the last {period} of your mail. "
    "Want me to look further back, to the last {nextPeriod}?"
)
MONTHS_PER_YEAR = 12
QUOTA_REPLY = "I've reached my daily AI limit — please try again tomorrow."
FAILURE_REPLY = "I couldn't generate an answer just now — please try again in a moment."
ATTACHMENT_ONLY_QUESTION = "What is in the attached file(s)?"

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


def describeMonths(months: int) -> str:
    """6 -> "6 months", 12 -> "year", 24 -> "2 years" (read after "the last")."""
    if months % MONTHS_PER_YEAR:
        return f"{months} months"
    years = months // MONTHS_PER_YEAR
    return "year" if years == 1 else f"{years} years"


@dataclass
class Answer:
    text: str
    sources: list[SourceDto] = field(default_factory=list)
    answered: bool = False  # a real answer, charged to the quota
    syncOfferMonths: int | None = None


class ChatService:
    """Answers one question: search the inbox, ask the model, cite the sources."""

    def __init__(self, session: Session):
        self.session = session
        self.conversations = ConversationService(session)
        self.search = SearchService(session)
        self.llm = LlmService()
        self.usage = UsageService(session)
        self.accounts = ConnectedAccountRepository(session)
        self.uploads = ChatUploadService(session)

    def handleQuestion(self, user: User, request: ChatRequestDto) -> ChatResponseDto:
        conversation = self.conversations.getOrCreate(user.id, request.conversation_id)
        uploads = self.uploads.claim(user.id, request.attachment_ids)
        if not request.message.strip() and not uploads:
            raise InvalidRequestError("The message is empty")
        try:
            question = self.conversations.addUserMessage(conversation, request.message, uploads)
        except Exception:
            self.session.rollback()
            raise QuotaExceededError("Failed to record your message. Please try again.") from None
        return self._reply(user, conversation, question, request.account_ids)

    def editQuestion(
        self, user: User, conversationId: uuid.UUID, messageId: uuid.UUID, request: EditMessageDto
    ) -> ChatResponseDto:
        """Saves the new text of a question and answers it again (later turns are dropped)."""
        conversation = self.conversations.requireOwned(conversationId, user.id)
        message = self.conversations.requireMessage(conversation, messageId)
        question = self.conversations.editUserMessage(conversation, message, request.content)
        return self._reply(user, conversation, question, request.account_ids)

    def _reply(
        self, user: User, conversation: Conversation, question: Message, accountIds: list[uuid.UUID] | None
    ) -> ChatResponseDto:
        answer = self._buildAnswer(user, conversation, question, accountIds)
        LlmUsageRepository(self.session).record(user.id, LlmPurpose.ANSWER, self.llm)

        try:
            reply = self.conversations.addAssistantMessage(conversation, answer.text, answer.sources, answer.syncOfferMonths)
        except Exception:
            self.session.rollback()
            raise QuotaExceededError("Server is saturated. Please try again later.") from None

        # Charge the quota only when a real answer was produced and stored.
        if answer.answered:
            self.usage.recordQuestion(user)

        return ChatResponseDto(
            conversation=ConversationDto.fromModel(conversation),
            question=ChatMessageDto.fromModel(question),
            message=ChatMessageDto.fromModel(reply),
        )

    def _buildAnswer(
        self, user: User, conversation: Conversation, question: Message, accountIds: list[uuid.UUID] | None
    ) -> Answer:
        text = question.content or ""
        attachments = [self._toLlmAttachment(upload) for upload in self.uploads.withData(question.id)]
        if not attachments and ChatCommandService.isCommand(text):
            reply = ChatCommandService(self.session).run(user, text)
            return Answer(reply.content, reply.sources)
        if not attachments and self.isSmallTalk(text):
            return Answer(SMALL_TALK_REPLY)

        hits: list[SearchHit] = []
        if text.strip():
            history: list[Message] = self.conversations.recentMessages(conversation, HISTORY_TURNS)[:-1]  # without this question
            query = self.llm.rewriteQuery(history, text)
            hits = self.search.search(
                user.id,
                query,
                accountIds=accountIds,
                limit=SOURCES_FOR_PROMPT,
                minSimilarity=settings.search_min_similarity,
            )
        if not hits and not attachments:
            return self._notFound(user.id, accountIds)

        prompt = text.strip() or ATTACHMENT_ONLY_QUESTION
        llmSources = [self._toLlmSource(hit) for hit in hits]
        try:
            if attachments:
                answerText = self.llm.answer(prompt, llmSources, attachments)
            else:
                answerText = self.llm.answer(prompt, llmSources)
        except LlmQuotaLimitedError:
            return Answer(QUOTA_REPLY)
        except Exception:
            return Answer(FAILURE_REPLY)

        if not answerText or not answerText.strip():
            return Answer(FAILURE_REPLY)
        return Answer(answerText, self._citedSources(user.id, answerText, hits) if hits else [], answered=True)

    def _notFound(self, userId: uuid.UUID, accountIds: list[uuid.UUID] | None) -> Answer:
        """Nothing matched. If the searched inboxes only hold recent mail, offer to look further back."""
        accounts = [
            account for account in self.accounts.listActiveForUser(userId) if not accountIds or account.id in accountIds
        ]
        if not accounts:
            return Answer(NOT_FOUND_REPLY)
        months = min(account.sync_months for account in accounts)
        if months >= MAX_SYNC_MONTHS:
            return Answer(NOT_FOUND_IN_WINDOW_REPLY.format(period=describeMonths(months)))
        nextMonths = min(months + SYNC_MONTHS_STEP, MAX_SYNC_MONTHS)
        text = SYNC_OFFER_REPLY.format(period=describeMonths(months), nextPeriod=describeMonths(nextMonths))
        return Answer(text, syncOfferMonths=nextMonths)

    @staticmethod
    def _toLlmAttachment(upload: ChatUpload) -> LlmAttachment:
        if ChatUploadService.isInline(upload):
            return LlmAttachment(upload.filename, upload.mime_type, data=upload.data)
        return LlmAttachment(upload.filename, upload.mime_type, text=upload.extracted_text)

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
        return gmailMessageUrl(providerKey, email)
