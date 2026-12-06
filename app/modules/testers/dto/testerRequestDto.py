import uuid
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.modules.telegram.alertInterests import normalizeSender
from app.modules.testers.models.testerRequest import TesterRequest, TesterRequestStatus

MAX_NAME_CHARS = 120
MAX_MOTIVATION_CHARS = 1000


class JoinTestTeamDto(BaseModel):
    """Sent from the landing page."""

    name: str = Field(min_length=1, max_length=MAX_NAME_CHARS)
    email: str = Field(max_length=255)
    motivation: str | None = Field(default=None, max_length=MAX_MOTIVATION_CHARS)

    @field_validator("name")
    @classmethod
    def trimmedName(cls, value: str) -> str:
        value = " ".join(value.split())
        if not value:
            raise ValueError("Enter your name")
        return value

    @field_validator("email")
    @classmethod
    def emailAddress(cls, value: str) -> str:
        address = normalizeSender(value)
        if address is None:
            raise ValueError("Enter a valid email address")
        return address

    @field_validator("motivation")
    @classmethod
    def optionalText(cls, value: str | None) -> str | None:
        value = (value or "").strip()
        return value or None


class TesterRequestDto(BaseModel):
    """A join request, as the admin panel shows it."""

    id: uuid.UUID
    name: str
    email: str
    motivation: str | None
    status: TesterRequestStatus
    created_at: datetime
    decided_at: datetime | None
    notified_at: datetime | None

    @classmethod
    def fromModel(cls, request: TesterRequest) -> "TesterRequestDto":
        return cls(
            id=request.id,
            name=request.name,
            email=request.email,
            motivation=request.motivation,
            status=request.status,
            created_at=request.created_at,
            decided_at=request.decided_at,
            notified_at=request.notified_at,
        )


class AcceptTesterDto(BaseModel):
    """An optional personal note added to the acceptance email."""

    note: str | None = Field(default=None, max_length=MAX_MOTIVATION_CHARS)
