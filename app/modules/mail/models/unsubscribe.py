import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, UniqueConstraint, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import ModelBase
from app.core.enumValues import enumValues


class UnsubscribeMethod(str, enum.Enum):
    ONE_CLICK = "one_click"  # RFC 8058: Recall sent the request itself
    LINK = "link"  # the user finished on the sender's page
    MAILTO = "mailto"  # the user sent the unsubscribe email


class Unsubscribe(ModelBase):
    """A mailing list the user left (or asked to leave) through Recall."""

    __tablename__ = "unsubscribes"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    account_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("connected_accounts.id", ondelete="CASCADE"))
    sender_address: Mapped[str] = mapped_column(String(255), nullable=False)  # lower-case address
    method: Mapped[UnsubscribeMethod] = mapped_column(
        Enum(UnsubscribeMethod, name="unsubscribe_method", create_type=True, values_callable=enumValues), nullable=False
    )
    target: Mapped[str | None] = mapped_column(Text())  # the URL or mailto used
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (UniqueConstraint("account_id", "sender_address"),)
