import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Index, Integer, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import ModelBase
from app.core.enumValues import enumValues


class LlmPurpose(str, enum.Enum):
    ANSWER = "answer"  # a chat question, with its query rewrite
    DIGEST = "digest"
    TRANSCRIBE = "transcribe"


class LlmUsage(ModelBase):
    """Tokens one AI call (or a few for the same purpose) used, as the provider reported them."""

    __tablename__ = "llm_usage"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    purpose: Mapped[LlmPurpose] = mapped_column(
        Enum(LlmPurpose, name="llm_purpose", create_type=True, values_callable=enumValues), nullable=False
    )
    tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (Index("ix_llm_usage_created", "created_at"),)
