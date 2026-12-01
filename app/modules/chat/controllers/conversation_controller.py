import uuid

from sqlalchemy.orm import Session

from app.core.dto.api_response_dto import ApiResponseDto
from app.modules.chat.dto.chat_message_dto import ChatMessageDto
from app.modules.chat.dto.conversation_dto import ConversationDto, CreateConversationDto
from app.modules.chat.services.conversation_service import ConversationService
from app.modules.users.models.user import User


class ConversationController:
    def __init__(self, session: Session):
        self.service = ConversationService(session)

    def listConversations(self, user: User) -> ApiResponseDto:
        return ApiResponseDto.ok([ConversationDto.fromModel(c) for c in self.service.listForUser(user.id)])

    def createConversation(self, user: User, request: CreateConversationDto | None) -> ApiResponseDto:
        conversation = self.service.create(user.id, request.title if request else None)
        return ApiResponseDto.ok(ConversationDto.fromModel(conversation), "Conversation created")

    def listMessages(self, user: User, conversationId: uuid.UUID) -> ApiResponseDto:
        conversation = self.service.requireOwned(conversationId, user.id)
        return ApiResponseDto.ok([ChatMessageDto.fromModel(m) for m in self.service.listMessages(conversation)])

    def deleteConversation(self, user: User, conversationId: uuid.UUID) -> ApiResponseDto:
        self.service.delete(self.service.requireOwned(conversationId, user.id))
        return ApiResponseDto.ok(None, "Conversation deleted")
