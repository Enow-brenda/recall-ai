import enum
import uuid

from pydantic import BaseModel


class SourceType(str, enum.Enum):
    EMAIL = "email"
    ATTACHMENT = "attachment"
    LINK = "link"


class SourceDto(BaseModel):
    """A source cited in an answer; mirrors the frontend Source type."""

    type: SourceType
    ref_id: uuid.UUID
    account_label: str | None = None
    subject: str | None = None
    sender: str | None = None
    snippet: str
    url: str | None = None
