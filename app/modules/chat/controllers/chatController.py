from sqlalchemy.orm import Session

from app.core.dto.apiResponseDto import ApiResponseDto
from app.modules.chat.dto.chatMessageDto import ChatRequestDto
from app.modules.chat.services.chatService import ChatService
from app.modules.users.models.user import User


class ChatController:
    def __init__(self, session: Session):
        self.service = ChatService(session)

    def ask(self, user: User, request: ChatRequestDto) -> ApiResponseDto:
        return ApiResponseDto.ok(self.service.handleQuestion(user, request))
