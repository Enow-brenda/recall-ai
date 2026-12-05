import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, LargeBinary, String, func, text
from sqlalchemy.orm import Mapped, deferred, mapped_column

from app.core.database import ModelBase

IMAGE_MIME_PREFIX = "image/"


class ChatUpload(ModelBase):
    """An image or file the user attached to a chat message.

    Uploaded first (message_id empty), then linked to the question it was sent
    with. The bytes live in the database so deleting a message, a conversation
    or the account removes them too.
    """

    __tablename__ = "chat_uploads"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    message_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("messages.id", ondelete="CASCADE"), index=True, nullable=True
    )

    filename: Mapped[str] = mapped_column(String(255))
    mime_type: Mapped[str] = mapped_column(String(127))
    size_bytes: Mapped[int]
    data: Mapped[bytes] = deferred(mapped_column(LargeBinary))
    extracted_text: Mapped[str | None]

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    def isImage(self) -> bool:
        return self.mime_type.startswith(IMAGE_MIME_PREFIX)
