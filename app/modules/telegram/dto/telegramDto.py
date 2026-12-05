from pydantic import BaseModel, Field

from app.modules.telegram.models.telegramLink import TelegramLink


class TelegramStatusDto(BaseModel):
    """What the Settings page shows about Telegram."""

    available: bool  # the server has a bot configured
    linked: bool
    username: str | None = None
    alerts_enabled: bool = True
    bot_username: str | None = None

    @classmethod
    def fromModel(cls, link: TelegramLink | None, botUsername: str | None, available: bool) -> "TelegramStatusDto":
        linked = link is not None and link.isLinked()
        return cls(
            available=available,
            linked=linked,
            username=link.telegram_username if linked else None,
            alerts_enabled=link.alerts_enabled if link is not None else True,
            bot_username=botUsername,
        )


class TelegramConnectDto(BaseModel):
    """Open this link to finish linking in Telegram; it works once, for a few minutes."""

    url: str
    expires_in_seconds: int


class TelegramSettingsDto(BaseModel):
    alerts_enabled: bool


# Incoming updates (only the fields Recall reads; Telegram sends many more).


class TelegramUserDto(BaseModel):
    id: int
    username: str | None = None
    first_name: str | None = None


class TelegramChatDto(BaseModel):
    id: int
    type: str


class TelegramMessageDto(BaseModel):
    message_id: int
    chat: TelegramChatDto
    from_: TelegramUserDto | None = Field(default=None, alias="from")
    text: str | None = None


class TelegramUpdateDto(BaseModel):
    update_id: int
    message: TelegramMessageDto | None = None
