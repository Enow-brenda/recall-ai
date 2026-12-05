from sqlalchemy.orm import Session

from app.core.dto.apiResponseDto import ApiResponseDto
from app.modules.mail.dto.subscriptionDto import UnsubscribeOutcome, UnsubscribeRequestDto
from app.modules.mail.services.subscriptionService import SubscriptionService
from app.modules.users.models.user import User


class SubscriptionController:
    def __init__(self, session: Session):
        self.service = SubscriptionService(session)

    def list(self, user: User) -> ApiResponseDto:
        return ApiResponseDto.ok(self.service.listForUser(user.id))

    def unsubscribe(self, user: User, request: UnsubscribeRequestDto) -> ApiResponseDto:
        result = self.service.unsubscribe(user.id, request)
        message = "Unsubscribed" if result.outcome == UnsubscribeOutcome.UNSUBSCRIBED else "Finish on the sender's page"
        return ApiResponseDto.ok(result, message)
