import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import ServiceUnavailableError
from app.modules.telegram.dto.telegramDto import TelegramConnectDto, TelegramSettingsDto, TelegramStatusDto
from app.modules.telegram.models.telegramLink import TelegramLink
from app.modules.telegram.repositories.telegramLinkRepository import TelegramLinkRepository

LINK_TOKEN_TTL = timedelta(minutes=15)
LINK_TOKEN_BYTES = 24  # 32 url-safe characters; Telegram allows up to 64
DEEP_LINK_URL = "https://t.me/{bot}?start={token}"


class TelegramLinkService:
    """Links a Recall user to their Telegram chat through a one-time deep link."""

    def __init__(self, session: Session):
        self.session = session
        self.links = TelegramLinkRepository(session)

    def status(self, userId: uuid.UUID) -> TelegramStatusDto:
        return TelegramStatusDto.fromModel(
            self.links.findForUser(userId), settings.telegram_bot_username or None, settings.telegramEnabled()
        )

    def startLink(self, userId: uuid.UUID) -> TelegramConnectDto:
        """A fresh t.me link; opening it in Telegram links that chat to this user."""
        if not settings.telegramEnabled():
            raise ServiceUnavailableError("Telegram is not set up on this server")
        token = secrets.token_urlsafe(LINK_TOKEN_BYTES)
        link = self.links.findForUser(userId) or self.links.add(TelegramLink(user_id=userId))
        link.link_token_hash = self.hashToken(token)
        link.link_token_expires_at = self._now() + LINK_TOKEN_TTL
        self.session.commit()
        return TelegramConnectDto(
            url=DEEP_LINK_URL.format(bot=settings.telegram_bot_username, token=token),
            expires_in_seconds=int(LINK_TOKEN_TTL.total_seconds()),
        )

    def completeLink(self, token: str, chatId: int, username: str | None) -> TelegramLink | None:
        """Called when the bot receives /start <token>. None when the token is unknown or expired."""
        link = self.links.findByTokenHash(self.hashToken(token))
        if link is None or link.link_token_expires_at is None or link.link_token_expires_at < self._now():
            return None
        # One Telegram chat belongs to one Recall user at a time.
        previous = self.links.findByChat(chatId)
        if previous is not None and previous.id != link.id:
            self.links.delete(previous)
            self.session.flush()
        link.chat_id = chatId
        link.telegram_username = username
        link.linked_at = self._now()
        link.link_token_hash = None
        link.link_token_expires_at = None
        self.session.commit()
        return link

    def updateSettings(self, userId: uuid.UUID, request: TelegramSettingsDto) -> TelegramStatusDto:
        link = self.links.findForUser(userId) or self.links.add(TelegramLink(user_id=userId))
        if request.alerts_enabled is not None:
            link.alerts_enabled = request.alerts_enabled
        if request.alert_categories is not None:
            link.alert_categories = [category.value for category in request.alert_categories]
        self.session.commit()
        return self.status(userId)

    def unlink(self, userId: uuid.UUID) -> None:
        link = self.links.findForUser(userId)
        if link is not None:
            self.links.delete(link)
            self.session.commit()

    def unlinkChat(self, chatId: int) -> bool:
        link = self.links.findByChat(chatId)
        if link is None:
            return False
        self.links.delete(link)
        self.session.commit()
        return True

    @staticmethod
    def hashToken(token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)
