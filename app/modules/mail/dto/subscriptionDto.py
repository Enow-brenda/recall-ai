import enum
import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class UnsubscribeOption(str, enum.Enum):
    ONE_CLICK = "one_click"  # Recall can unsubscribe by itself
    LINK = "link"  # the sender's page has to be opened
    MAILTO = "mailto"  # an email has to be sent
    NONE = "none"  # the header has nothing usable


class SubscriptionDto(BaseModel):
    """A sender that mails the user through a mailing list."""

    account_id: uuid.UUID
    account_label: str | None = None
    sender_address: str
    sender_name: str | None = None
    email_count: int
    last_subject: str | None = None
    last_sent_at: datetime
    option: UnsubscribeOption
    unsubscribed_at: datetime | None = None


class UnsubscribeRequestDto(BaseModel):
    account_id: uuid.UUID
    sender_address: str = Field(max_length=255)


class UnsubscribeOutcome(str, enum.Enum):
    UNSUBSCRIBED = "unsubscribed"  # done: the sender confirmed the request
    OPEN_LINK = "open_link"  # open `url` to finish on the sender's page
    OPEN_MAILTO = "open_mailto"  # send the email that `url` prepares


class UnsubscribeResultDto(BaseModel):
    outcome: UnsubscribeOutcome
    url: str | None = None
    subscription: SubscriptionDto
