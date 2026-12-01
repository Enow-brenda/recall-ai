import uuid
from datetime import datetime

from pydantic import BaseModel

from app.modules.chat.models.conversation import Conversation


class ConversationDto(BaseModel):
    id: uuid.UUID
    title: str
    started_at: datetime
    last_modified_at: datetime

    @classmethod
    def fromModel(cls, conversation: Conversation) -> "ConversationDto":
        return cls(
            id=conversation.id,
            title=conversation.title,
            started_at=conversation.started_at,
            last_modified_at=conversation.last_modified_at,
        )


class CreateConversationDto(BaseModel):
    title: str | None = None
