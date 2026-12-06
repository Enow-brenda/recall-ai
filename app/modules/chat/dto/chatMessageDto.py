import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.modules.chat.dto.chatUploadDto import ChatUploadDto
from app.modules.chat.dto.conversationDto import ConversationDto
from app.modules.chat.dto.sourceDto import SourceDto
from app.modules.chat.models.message import Message, MessageDirection, MessageStatus

MAX_MESSAGE_CHARS = 8000
MAX_ATTACHMENTS_PER_MESSAGE = 5


class ChatMessageDto(BaseModel):
    id: uuid.UUID
    conversation_id: uuid.UUID
    direction: MessageDirection
    content: str
    status: MessageStatus
    sources: list[SourceDto] | None = None
    sync_offer_months: int | None = None
    attachments: list[ChatUploadDto] = []
    created_at: datetime
    edited_at: datetime | None = None

    @classmethod
    def fromModel(cls, message: Message) -> "ChatMessageDto":
        return cls(
            id=message.id,
            conversation_id=message.conversation_id,
            direction=message.direction,
            content=message.content,
            status=message.status,
            sources=message.getSources() or None,
            sync_offer_months=message.sync_offer_months,
            attachments=[ChatUploadDto.fromModel(upload) for upload in message.uploads],
            created_at=message.created_at,
            edited_at=message.edited_at,
        )


class ChatRequestDto(BaseModel):
    conversation_id: uuid.UUID | None = None
    message: str = Field(default="", max_length=MAX_MESSAGE_CHARS)
    account_ids: list[uuid.UUID] | None = None
    # Uploaded first with POST /chat/uploads.
    attachment_ids: list[uuid.UUID] | None = Field(default=None, max_length=MAX_ATTACHMENTS_PER_MESSAGE)


class EditMessageDto(BaseModel):
    content: str = Field(max_length=MAX_MESSAGE_CHARS)
    account_ids: list[uuid.UUID] | None = None


class ChatResponseDto(BaseModel):
    conversation: ConversationDto
    # The question as stored (server id, time, attachments), and Recall's reply.
    question: ChatMessageDto
    message: ChatMessageDto


class DeletedMessagesDto(BaseModel):
    deleted_ids: list[uuid.UUID]
