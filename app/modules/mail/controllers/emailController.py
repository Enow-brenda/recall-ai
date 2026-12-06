import uuid

from sqlalchemy.orm import Session

from app.core.dto.apiResponseDto import ApiResponseDto
from app.modules.mail.services.emailViewService import EmailViewService
from app.modules.users.models.user import User


class EmailController:
    def __init__(self, session: Session):
        self.service = EmailViewService(session)

    def get(self, user: User, sourceId: uuid.UUID) -> ApiResponseDto:
        return ApiResponseDto.ok(self.service.getForSource(user.id, sourceId))
