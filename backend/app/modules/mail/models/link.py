import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import ModelBase
from app.modules.mail.models.email import Email


class Link(ModelBase):
    """A URL found in an email body, with the text around it."""

    __tablename__ = "links"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))
    email_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("emails.id", ondelete="CASCADE"), index=True)

    url: Mapped[str] = mapped_column(Text(), nullable=False)
    domain: Mapped[str | None] = mapped_column(String(255))
    context_snippet: Mapped[str | None] = mapped_column(Text())

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    email: Mapped[Email] = relationship(back_populates="links")
