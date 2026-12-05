from pydantic import BaseModel, Field, field_validator

from app.modules.telegram.alertCategories import DEFAULT_ALERT_CATEGORIES, AlertCategory, parseCategories

from app.modules.telegram.models.telegramLink import TelegramLink


class TelegramStatusDto(BaseModel):
    """What the Settings page shows about Telegram."""

    available: bool  # the server has a bot configured
    linked: bool
    username: str | None = None
    alerts_enabled: bool = True
    alert_categories: list[AlertCategory] = [AlertCategory(value) for value in DEFAULT_ALERT_CATEGORIES]
    bot_username: str | None = None

    @classmethod
    def fromModel(cls, link: TelegramLink | None, botUsername: str | None, available: bool) -> "TelegramStatusDto":
        linked = link is not None and link.isLinked()
        return cls(
            available=available,
            linked=linked,
            username=link.telegram_username if linked else None,
            alerts_enabled=link.alerts_enabled if link is not None else True,
            alert_categories=parseCategories(link.alert_categories if link is not None else DEFAULT_ALERT_CATEGORIES),
            bot_username=botUsername,
        )


class TelegramConnectDto(BaseModel):
    """Open this link to finish linking in Telegram; it works once, for a few minutes."""

    url: str
    expires_in_seconds: int


class TelegramSettingsDto(BaseModel):
    """Leave a field out to keep its current value."""

    alerts_enabled: bool | None = None
    alert_categories: list[AlertCategory] | None = None

    @field_validator("alert_categories")
    @classmethod
    def atLeastOne(cls, value: list[AlertCategory] | None) -> list[AlertCategory] | None:
        if value is not None and not value:
            raise ValueError("Pick at least one category, or turn alerts off")
        return list(dict.fromkeys(value)) if value is not None else None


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
