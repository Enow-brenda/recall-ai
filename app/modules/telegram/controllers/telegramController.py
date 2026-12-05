import secrets

from fastapi import BackgroundTasks
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import database
from app.core.dto.apiResponseDto import ApiResponseDto
from app.core.exceptions import PermissionDeniedError
from app.modules.telegram.dto.telegramDto import TelegramSettingsDto, TelegramUpdateDto
from app.modules.telegram.services.telegramBotService import TelegramAnswerService, TelegramBotService
from app.modules.telegram.services.telegramLinkService import TelegramLinkService
from app.modules.users.models.user import User


class TelegramController:
    def __init__(self, session: Session):
        self.session = session
        self.linking = TelegramLinkService(session)

    def status(self, user: User) -> ApiResponseDto:
        return ApiResponseDto.ok(self.linking.status(user.id))

    def connect(self, user: User) -> ApiResponseDto:
        return ApiResponseDto.ok(self.linking.startLink(user.id), "Open the link in Telegram")

    def updateSettings(self, user: User, request: TelegramSettingsDto) -> ApiResponseDto:
        return ApiResponseDto.ok(self.linking.updateSettings(user.id, request), "Saved")

    def senderSuggestions(self, user: User) -> ApiResponseDto:
        return ApiResponseDto.ok(self.linking.suggestSenders(user.id))

    def disconnect(self, user: User) -> ApiResponseDto:
        self.linking.unlink(user.id)
        return ApiResponseDto.ok(self.linking.status(user.id), "Telegram disconnected")

    def receive(self, update: TelegramUpdateDto, secret: str | None, background: BackgroundTasks) -> ApiResponseDto:
        expected = settings.telegram_webhook_secret
        if not settings.telegramEnabled() or not secret or not secrets.compare_digest(secret, expected):
            raise PermissionDeniedError("Invalid webhook secret")
        question = TelegramBotService(self.session).handleUpdate(update)
        if question is not None:
            # Answer after replying 200, so Telegram does not resend the update.
            background.add_task(TelegramAnswerService(database).answer, question)
        return ApiResponseDto.ok(None, "Received")
