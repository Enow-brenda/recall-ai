from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, Field, field_validator

from app.modules.telegram.alertCategories import DEFAULT_ALERT_CATEGORIES, AlertCategory, parseCategories
from app.modules.telegram.alertInterests import (
    MAX_IMPORTANT_SENDERS,
    MAX_IMPORTANT_TOPICS,
    MAX_TOPIC_CHARS,
    MIN_TOPIC_CHARS,
    normalizeSender,
    normalizeTopic,
)
from app.modules.telegram.models.telegramLink import DEFAULT_DIGEST_HOUR, DEFAULT_TIME_ZONE, TelegramLink

LAST_HOUR = 23


class TelegramStatusDto(BaseModel):
    """What the Settings page shows about Telegram."""

    available: bool  # the server has a bot configured
    linked: bool
    username: str | None = None
    alerts_enabled: bool = True
    alert_categories: list[AlertCategory] = [AlertCategory(value) for value in DEFAULT_ALERT_CATEGORIES]
    important_senders: list[str] = []
    important_topics: list[str] = []
    digest_enabled: bool = False
    digest_hour: int = DEFAULT_DIGEST_HOUR
    time_zone: str = DEFAULT_TIME_ZONE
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
            important_senders=list(link.important_senders or []) if link is not None else [],
            important_topics=list(link.important_topics or []) if link is not None else [],
            digest_enabled=link.digest_enabled if link is not None else False,
            digest_hour=link.digest_hour if link is not None else DEFAULT_DIGEST_HOUR,
            time_zone=link.time_zone if link is not None else DEFAULT_TIME_ZONE,
            bot_username=botUsername,
        )


class SenderSuggestionDto(BaseModel):
    """Someone who writes to the user, offered when picking important people."""

    address: str
    name: str | None = None
    email_count: int


class TelegramConnectDto(BaseModel):
    """Open this link to finish linking in Telegram; it works once, for a few minutes."""

    url: str
    expires_in_seconds: int


class TelegramSettingsDto(BaseModel):
    """Leave a field out to keep its current value."""

    alerts_enabled: bool | None = None
    alert_categories: list[AlertCategory] | None = None
    important_senders: list[str] | None = Field(default=None, max_length=MAX_IMPORTANT_SENDERS)
    important_topics: list[str] | None = Field(default=None, max_length=MAX_IMPORTANT_TOPICS)
    digest_enabled: bool | None = None
    digest_hour: int | None = Field(default=None, ge=0, le=LAST_HOUR)
    time_zone: str | None = Field(default=None, max_length=64)

    @field_validator("time_zone")
    @classmethod
    def knownTimeZone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError(f"Unknown time zone: {value[:64]}")
        return value

    @field_validator("important_senders")
    @classmethod
    def emailAddresses(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        addresses = []
        for item in value:
            address = normalizeSender(item)
            if address is None:
                raise ValueError(f"Not an email address: {item[:80]}")
            addresses.append(address)
        return list(dict.fromkeys(addresses))

    @field_validator("important_topics")
    @classmethod
    def topicWords(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        topics = [normalizeTopic(item) for item in value]
        for topic in topics:
            if not MIN_TOPIC_CHARS <= len(topic) <= MAX_TOPIC_CHARS:
                raise ValueError(f"Topics are {MIN_TOPIC_CHARS} to {MAX_TOPIC_CHARS} characters")
        return list(dict.fromkeys(topics))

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
