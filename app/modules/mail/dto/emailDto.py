import enum
import uuid
from datetime import datetime

from pydantic import BaseModel


class BodyFormat(str, enum.Enum):
    TEXT = "text"
    HTML = "html"  # shown in a sandboxed frame, scripts off


class EmailAttachmentDto(BaseModel):
    id: uuid.UUID
    filename: str
    mime_type: str | None = None
    size_bytes: int | None = None


class EmailLinkDto(BaseModel):
    url: str
    domain: str | None = None


class EmailDetailDto(BaseModel):
    """A whole stored email, for reading it inside Recall."""

    id: uuid.UUID
    account_label: str | None = None
    subject: str | None = None
    sender: str | None = None
    sent_at: datetime
    body: str
    body_format: BodyFormat
    url: str | None = None  # the message in the provider's own app (Gmail)
    attachments: list[EmailAttachmentDto]
    links: list[EmailLinkDto]
    # Set when the email was opened from one of its attachments.
    focus_attachment_id: uuid.UUID | None = None
