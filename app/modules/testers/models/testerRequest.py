import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import ModelBase
from app.core.enumValues import enumValues


class TesterRequestStatus(str, enum.Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"


class TesterRequest(ModelBase):
    """Someone who asked, from the landing page, to join the test team."""

    __tablename__ = "tester_requests"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)  # lower-case
    motivation: Mapped[str | None] = mapped_column(Text())
    status: Mapped[TesterRequestStatus] = mapped_column(
        Enum(TesterRequestStatus, name="tester_request_status", create_type=True, values_callable=enumValues),
        default=TesterRequestStatus.PENDING,
        server_default=TesterRequestStatus.PENDING.value,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # When the acceptance email went out; None if it was not sent (yet).
    notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
