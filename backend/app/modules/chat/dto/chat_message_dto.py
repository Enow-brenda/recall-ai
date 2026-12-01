import uuid
from datetime import datetime

from pydantic import BaseModel

from app.modules.chat.dto.conversation_dto import ConversationDto
from app.modules.chat.dto.source_dto import SourceDto
from app.modules.chat.models.message import Message, MessageDirection, MessageStatus


class ChatMessageDto(BaseModel):
    id: uuid.UUID
    conversation_id: uuid.UUID
    direction: MessageDirection
    content: str
    status: MessageStatus
    sources: list[SourceDto] | None = None
    created_at: datetime

    @classmethod
    def fromModel(cls, message: Message) -> "ChatMessageDto":
        return cls(
            id=message.id,
            conversation_id=message.conversation_id,
            direction=message.direction,
            content=message.content,
            status=message.status,
            sources=message.getSources() or None,
            created_at=message.created_at,
        )


class ChatRequestDto(BaseModel):
    conversation_id: uuid.UUID | None = None
    message: str
    account_ids: list[uuid.UUID] | None = None


class ChatResponseDto(BaseModel):
    conversation: ConversationDto
    message: ChatMessageDto
