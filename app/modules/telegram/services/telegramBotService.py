import logging
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.database import Database
from app.core.exceptions import AppError, QuotaExceededError
from app.modules.chat.dto.chatMessageDto import MAX_MESSAGE_CHARS, ChatRequestDto
from app.modules.chat.repositories.conversationRepository import ConversationRepository
from app.modules.chat.services.chatService import ChatService
from app.modules.telegram.dto.telegramDto import TelegramMessageDto, TelegramUpdateDto
from app.modules.telegram.models.telegramLink import TelegramLink
from app.modules.telegram.repositories.telegramLinkRepository import TelegramLinkRepository
from app.modules.telegram.services.dailyDigestService import DailyDigestService
from app.modules.telegram.services.telegramClient import TelegramClient, TelegramError
from app.modules.telegram.services.telegramFormatter import TelegramFormatter
from app.modules.telegram.services.telegramLinkService import TelegramLinkService
from app.modules.users.repositories.userRepository import UserRepository
from app.modules.users.services.usageService import UsageService

logger = logging.getLogger(__name__)

PRIVATE_CHAT = "private"

# Shown in Telegram's command menu (scripts/setTelegramWebhook.py registers them).
BOT_COMMANDS = [
    ("new", "Start a new conversation"),
    ("alerts", "Turn important-mail alerts on or off"),
    ("digest", "Today's digest now, or /digest on · off"),
    ("help", "What Recall can do here"),
    ("stop", "Disconnect this chat from Recall"),
]

WELCOME_TEXT = (
    "<b>Recall is connected.</b>\n\n"
    "Ask me anything about your inbox, like <i>“find the invoice from the design agency”</i>. "
    "I'll also message you here when important mail arrives.\n\n"
    "/new starts a fresh conversation · /alerts turns alerts on or off · "
    "/digest sends a summary of the last day's mail · /stop disconnects."
)
NOT_LINKED_TEXT = (
    "Hi! To use Recall here, open <b>Settings → Telegram</b> in Recall and press "
    "<b>Connect Telegram</b>. The link it gives you connects this chat to your account."
)
LINK_EXPIRED_TEXT = "That link has expired or was already used. Open Recall's Settings and press <b>Connect Telegram</b> again."
HELP_TEXT = (
    "Send me a question about your email and I'll answer with the messages it came from.\n\n"
    "/new — start a new conversation\n"
    "/alerts on · /alerts off — important-mail alerts\n"
    "/digest — a summary of the last 24 hours now\n"
    "/digest on · /digest off — that summary every morning\n"
    "/stop — disconnect this chat"
)
NEW_CONVERSATION_TEXT = "Starting a new conversation. What would you like to recall?"
ALERTS_ON_TEXT = "Important-mail alerts are <b>on</b>."
ALERTS_OFF_TEXT = "Important-mail alerts are <b>off</b>."
DIGEST_ON_TEXT = "The daily digest is <b>on</b>. It arrives at {hour}:00 ({zone}); change the time in Recall's Settings."
DIGEST_OFF_TEXT = "The daily digest is <b>off</b>."
UNLINKED_TEXT = "This chat is disconnected from Recall. You can reconnect it from Recall's Settings."
QUOTA_TEXT = "You've used all of today's questions. They reset at midnight UTC."
ERROR_TEXT = "Something went wrong while answering. Please try again in a moment."
TEXT_ONLY_TEXT = "I can only read text messages for now."
SWITCH_WORDS = {"on": True, "off": False}


@dataclass
class PendingQuestion:
    """A question to answer after the webhook has returned (answers take seconds)."""

    chatId: int
    text: str


@dataclass
class PendingDigest:
    """A digest asked for with /digest, built after the webhook has returned (it calls the AI)."""

    chatId: int


class TelegramBotService:
    """Handles what people send to the Recall bot."""

    def __init__(self, session: Session, client: TelegramClient | None = None):
        self.session = session
        self.client = client or TelegramClient()
        self.links = TelegramLinkRepository(session)
        self.linking = TelegramLinkService(session)

    def handleUpdate(self, update: TelegramUpdateDto) -> PendingQuestion | PendingDigest | None:
        message = update.message
        if message is None or message.chat.type != PRIVATE_CHAT:
            return None  # edits, groups, channels: ignored
        chatId = message.chat.id
        text = (message.text or "").strip()
        if not text:
            self._reply(chatId, TEXT_ONLY_TEXT)
            return None
        if text.startswith("/"):
            return self._handleCommand(message, text)
        if self.links.findByChat(chatId) is None:
            self._reply(chatId, NOT_LINKED_TEXT)
            return None
        return PendingQuestion(chatId, text[:MAX_MESSAGE_CHARS])

    def _handleCommand(self, message: TelegramMessageDto, text: str) -> PendingDigest | None:
        chatId = message.chat.id
        parts = text.split(maxsplit=1)
        command = parts[0][1:].split("@", 1)[0].lower()
        argument = parts[1].strip() if len(parts) > 1 else ""

        if command == "start":
            self._start(message, argument)
            return
        link = self.links.findByChat(chatId)
        if link is None:
            self._reply(chatId, NOT_LINKED_TEXT)
        elif command == "new":
            link.conversation_id = None
            self.session.commit()
            self._reply(chatId, NEW_CONVERSATION_TEXT)
        elif command == "alerts":
            self._setAlerts(link, argument.lower())
        elif command == "digest":
            if argument.lower() not in SWITCH_WORDS:
                return PendingDigest(chatId)
            self._setDigest(link, SWITCH_WORDS[argument.lower()])
        elif command in ("stop", "unlink"):
            self.linking.unlinkChat(chatId)
            self._reply(chatId, UNLINKED_TEXT)
        else:
            self._reply(chatId, HELP_TEXT)
        return None

    def _start(self, message: TelegramMessageDto, token: str) -> None:
        chatId = message.chat.id
        if not token:
            self._reply(chatId, WELCOME_TEXT if self.links.findByChat(chatId) else NOT_LINKED_TEXT)
            return
        username = message.from_.username if message.from_ else None
        link = self.linking.completeLink(token, chatId, username)
        self._reply(chatId, WELCOME_TEXT if link else LINK_EXPIRED_TEXT)

    def _setAlerts(self, link: TelegramLink, argument: str) -> None:
        enabled = SWITCH_WORDS.get(argument, not link.alerts_enabled)
        link.alerts_enabled = enabled
        self.session.commit()
        self._reply(link.chat_id, ALERTS_ON_TEXT if enabled else ALERTS_OFF_TEXT)

    def _setDigest(self, link: TelegramLink, enabled: bool) -> None:
        link.digest_enabled = enabled
        self.session.commit()
        text = DIGEST_ON_TEXT.format(hour=f"{link.digest_hour:02d}", zone=TelegramClient.escape(link.time_zone)) if enabled else DIGEST_OFF_TEXT
        self._reply(link.chat_id, text)

    def _reply(self, chatId: int, text: str) -> None:
        try:
            self.client.sendMessage(chatId, text)
        except TelegramError:
            logger.exception("Could not reply in Telegram chat %s", chatId)


class TelegramAnswerService:
    """Answers a question asked on Telegram with the same pipeline as the web chat.

    Runs after the webhook response, with its own database session.
    """

    def __init__(self, database: Database, client: TelegramClient | None = None):
        self.database = database
        self.client = client or TelegramClient()

    def answer(self, question: PendingQuestion) -> None:
        with self.client.keepTyping(question.chatId):
            try:
                text = self._buildReply(question)
            except Exception:
                logger.exception("Telegram answer failed for chat %s", question.chatId)
                text = ERROR_TEXT
        try:
            self.client.sendMessage(question.chatId, text)
        except TelegramError:
            logger.exception("Could not send the answer to Telegram chat %s", question.chatId)

    def _buildReply(self, question: PendingQuestion) -> str:
        with self.database.sessionScope() as session:
            link = TelegramLinkRepository(session).findByChat(question.chatId)
            if link is None:
                return NOT_LINKED_TEXT
            user = UserRepository(session).findById(link.user_id)
            if user is None:
                return NOT_LINKED_TEXT
            try:
                UsageService(session).ensureQuotaLeft(user)
            except QuotaExceededError:
                return QUOTA_TEXT

            conversationId = link.conversation_id
            if conversationId and ConversationRepository(session).findOwned(conversationId, user.id) is None:
                conversationId = None
            try:
                response = ChatService(session).handleQuestion(
                    user, ChatRequestDto(conversation_id=conversationId, message=question.text)
                )
            except AppError as error:
                return TelegramClient.escape(error.message)
            link.conversation_id = response.conversation.id
            reply = response.message
            return TelegramFormatter.answer(reply.content, reply.sources or [])


class TelegramDigestSender:
    """Sends the digest asked for with /digest, with its own database session."""

    def __init__(self, database: Database, client: TelegramClient | None = None):
        self.database = database
        self.client = client or TelegramClient()

    def send(self, request: PendingDigest) -> None:
        with self.client.keepTyping(request.chatId), self.database.sessionScope() as session:
            link = TelegramLinkRepository(session).findByChat(request.chatId)
            if link is not None:
                DailyDigestService(session, self.client).send(link)
