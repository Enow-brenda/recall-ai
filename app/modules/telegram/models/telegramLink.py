import uuid
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, SmallInteger, String, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import ModelBase
from app.modules.telegram.alertCategories import DEFAULT_ALERT_CATEGORIES

DEFAULT_DIGEST_HOUR = 8
DEFAULT_TIME_ZONE = "UTC"


class TelegramLink(ModelBase):
    """A user's Telegram chat with the Recall bot.

    Created when the user asks for a link: it then holds only a one-time
    token (hashed). Opening the bot with that token fills in the chat.
    """

    __tablename__ = "telegram_links"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)

    # Set once the user opened the bot with their link token.
    chat_id: Mapped[int | None] = mapped_column(BigInteger, unique=True)
    telegram_username: Mapped[str | None] = mapped_column(String(64))
    linked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # SHA-256 of the one-time token in the t.me deep link, and when it lapses.
    link_token_hash: Mapped[str | None] = mapped_column(String(64), unique=True)
    link_token_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Important new mail is pushed to the chat while this is on.
    alerts_enabled: Mapped[bool] = mapped_column(default=True, server_default=text("true"))
    # Which kinds of new mail count as alert-worthy (AlertCategory values).
    alert_categories: Mapped[list] = mapped_column(
        JSONB, default=lambda: list(DEFAULT_ALERT_CATEGORIES), server_default=text("'[\"important\"]'::jsonb")
    )
    # People (lower-case addresses) and topics (preset keys or the user's own
    # words) whose new mail always alerts, whatever its category.
    important_senders: Mapped[list] = mapped_column(JSONB, default=list, server_default=text("'[]'::jsonb"))
    important_topics: Mapped[list] = mapped_column(JSONB, default=list, server_default=text("'[]'::jsonb"))
    # A summary of the last day's mail, sent once a day at digest_hour in time_zone.
    digest_enabled: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    digest_hour: Mapped[int] = mapped_column(SmallInteger, default=DEFAULT_DIGEST_HOUR, server_default=text(str(DEFAULT_DIGEST_HOUR)))
    time_zone: Mapped[str] = mapped_column(String(64), default=DEFAULT_TIME_ZONE, server_default=DEFAULT_TIME_ZONE)
    digest_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The Recall conversation that questions asked on Telegram go to.
    conversation_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("conversations.id", ondelete="SET NULL"))

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    def isLinked(self) -> bool:
        return self.chat_id is not None
