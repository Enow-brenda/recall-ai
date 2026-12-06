import enum
import logging
import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
from pydantic import ValidationError
from sqlalchemy import DateTime, Enum, ForeignKey, Index, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import ModelBase
from app.core.enumValues import enumValues
from app.modules.chat.dto.sourceDto import SourceDto
from app.modules.chat.models.chatUpload import ChatUpload
from app.modules.mail.models.email import EMBEDDING_DIMENSION

logger = logging.getLogger(__name__)


class MessageDirection(str, enum.Enum):
    USER = "user"
    ASSISTANT = "assistant"


class MessageStatus(str, enum.Enum):
    PENDING = "pending"
    SENT = "sent"
    ERROR = "error"


class Message(ModelBase):
    """One turn in a conversation, from the user or from Recall."""

    __tablename__ = "messages"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))
    conversation_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"), index=True)

    direction: Mapped[MessageDirection] = mapped_column(
        Enum(MessageDirection, name="message_direction", create_type=True, values_callable=enumValues)
    )
    content: Mapped[str]
    status: Mapped[MessageStatus] = mapped_column(
        Enum(MessageStatus, name="message_status", create_type=True, values_callable=enumValues),
        default=MessageStatus.SENT,
    )

    sources: Mapped[list | None] = mapped_column(JSONB)  # assistant turns only, see getSources()
    # Assistant turns that found nothing: how many months back Recall offers to search next.
    sync_offer_months: Mapped[int | None]
    embedding: Mapped[list[float] | None] = mapped_column(Vector(EMBEDDING_DIMENSION))  # reserved

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    edited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    uploads: Mapped[list[ChatUpload]] = relationship(
        order_by=ChatUpload.created_at, lazy="selectin", passive_deletes=True
    )

    __table_args__ = (Index("ix_messages_conversation_created", "conversation_id", "created_at"),)

    def getSources(self) -> list[SourceDto]:
        result: list[SourceDto] = []
        for raw in self.sources or []:
            try:
                result.append(SourceDto.model_validate(raw))
            except ValidationError:
                logger.warning("Skipping malformed source on message %s", self.id)
        return result

    def setSources(self, sources: list[SourceDto]) -> None:
        self.sources = [source.model_dump(mode="json") for source in sources] or None
