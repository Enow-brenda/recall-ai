import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, ForeignKey, Index, String, Text, UniqueConstraint, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import ModelBase

EMBEDDING_DIMENSION = 1536


class Email(ModelBase):
    """A message fetched from a connected account."""

    __tablename__ = "emails"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    account_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("connected_accounts.id", ondelete="CASCADE"), index=True)

    external_id: Mapped[str] = mapped_column(String(255), nullable=False)
    thread_id: Mapped[str | None] = mapped_column(String(255), nullable=True)

    sender: Mapped[str | None] = mapped_column(String(255), nullable=True)
    subject: Mapped[str | None] = mapped_column(String(255))
    raw_body: Mapped[str] = mapped_column(Text(), nullable=False)
    summary: Mapped[str | None] = mapped_column(String(255))

    embedding: Mapped[list[float] | None] = mapped_column(Vector(EMBEDDING_DIMENSION))

    has_attachment: Mapped[bool] = mapped_column(default=False)
    has_link: Mapped[bool] = mapped_column(default=False)

    # Bulk-mail signals, for newsletter cleanup (unsubscribe) and importance.
    list_unsubscribe: Mapped[str | None] = mapped_column(Text())          # List-Unsubscribe header
    list_unsubscribe_one_click: Mapped[bool] = mapped_column(default=False, server_default=text("false"))  # RFC 8058
    list_id: Mapped[str | None] = mapped_column(String(255))              # List-Id header
    # True when DKIM or SPF passed, False when checked and both failed, None when unknown.
    sender_authenticated: Mapped[bool | None] = mapped_column()
    label_ids: Mapped[list | None] = mapped_column(JSONB)                 # Gmail labels (UNREAD, INBOX...)

    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    attachments: Mapped[list["Attachment"]] = relationship(  # noqa: F821
        back_populates="email", cascade="all, delete-orphan", passive_deletes=True
    )
    links: Mapped[list["Link"]] = relationship(  # noqa: F821
        back_populates="email", cascade="all, delete-orphan", passive_deletes=True
    )

    __table_args__ = (
        UniqueConstraint("account_id", "external_id"),
        Index("ix_emails_user_sent", "user_id", text("sent_at DESC")),
        Index(
            "ix_emails_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
            postgresql_where=text("embedding IS NOT NULL"),
        ),
    )
