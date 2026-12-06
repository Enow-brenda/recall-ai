from sqlalchemy.orm import Session

from app.core.dto.apiResponseDto import ApiResponseDto
from app.modules.push.dto.pushDto import PushSubscribeDto
from app.modules.push.services.pushService import PushService
from app.modules.users.models.user import User


class PushController:
    def __init__(self, session: Session):
        self.push = PushService(session)

    def status(self, user: User) -> ApiResponseDto:
        return ApiResponseDto.ok(self.push.status(user.id))

    def subscribe(self, user: User, request: PushSubscribeDto, userAgent: str | None) -> ApiResponseDto:
        return ApiResponseDto.ok(self.push.subscribe(user.id, request, userAgent), "Notifications on for this device")

    def unsubscribe(self, user: User, endpoint: str) -> ApiResponseDto:
        return ApiResponseDto.ok(self.push.unsubscribe(user.id, endpoint), "Notifications off for this device")
