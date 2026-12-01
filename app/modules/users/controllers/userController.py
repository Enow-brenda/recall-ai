from sqlalchemy.orm import Session

from app.core.dto.apiResponseDto import ApiResponseDto
from app.modules.users.dto.deleteAccountDto import DeleteAccountDto
from app.modules.users.models.user import User
from app.modules.users.services.userService import UserService


class UserController:
    def __init__(self, session: Session):
        self.service = UserService(session)

    def getProfile(self, user: User) -> ApiResponseDto:
        return ApiResponseDto.ok(self.service.getProfile(user.id))

    def getStats(self, user: User) -> ApiResponseDto:
        return ApiResponseDto.ok(self.service.getStats(user.id))

    def deleteAccount(self, user: User, request: DeleteAccountDto) -> ApiResponseDto:
        self.service.deleteAccount(user.id, request)
        return ApiResponseDto.ok(None, "Account deleted")
