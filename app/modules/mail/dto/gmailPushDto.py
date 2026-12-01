import base64

from pydantic import BaseModel, ValidationError


class GmailNotificationDto(BaseModel):
    """What Gmail publishes when a watched mailbox changes."""

    emailAddress: str
    historyId: int


class PubSubMessageDto(BaseModel):
    data: str = ""
    messageId: str | None = None


class PubSubPushDto(BaseModel):
    """The envelope a Pub/Sub push subscription POSTs to us."""

    message: PubSubMessageDto
    subscription: str | None = None

    def notification(self) -> GmailNotificationDto | None:
        """The Gmail notification inside, or None when the payload is not one."""
        try:
            return GmailNotificationDto.model_validate_json(base64.b64decode(self.message.data))
        except (ValueError, ValidationError):
            return None
