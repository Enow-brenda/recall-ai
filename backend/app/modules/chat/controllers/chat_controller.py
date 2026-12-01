from sqlalchemy.orm import Session

from app.core.dto.api_response_dto import ApiResponseDto
from app.modules.chat.dto.chat_message_dto import ChatRequestDto
from app.modules.chat.services.chat_service import ChatService
from app.modules.users.models.user import User


class ChatController:
    def __init__(self, session: Session):
        self.service = ChatService(session)

    def ask(self, user: User, request: ChatRequestDto) -> ApiResponseDto:
        return ApiResponseDto.ok(self.service.handleQuestion(user, request))
