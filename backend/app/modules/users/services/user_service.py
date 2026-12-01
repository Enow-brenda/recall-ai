import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import InvalidRequestError, NotFoundError
from app.modules.users.dto.delete_account_dto import DELETE_CONFIRMATION, DeleteAccountDto
from app.modules.users.dto.usage_stats_dto import UsageStatsDto
from app.modules.users.dto.user_profile_dto import UserProfileDto
from app.modules.users.models.plan import UNLIMITED_QUERIES
from app.modules.users.models.user import User
from app.modules.users.repositories.user_repository import UserRepository
from app.modules.users.services.usage_service import UsageService


class UserService:
    def __init__(self, session: Session):
        self.session = session
        self.users = UserRepository(session)
        self.usage = UsageService(session)

    def getProfile(self, userId: uuid.UUID) -> UserProfileDto:
        return UserProfileDto.fromModel(self._requireUser(userId))

    def getStats(self, userId: uuid.UUID) -> UsageStatsDto:
        user = self._requireUser(userId)
        self.usage.resetIfNewDay(user)
        limit = user.dailyLimit()
        return UsageStatsDto(
            emails_indexed=self.users.countEmails(userId),
            attachments=self.users.countAttachments(userId),
            links=self.users.countLinks(userId),
            conversations=self.users.countConversations(userId),
            messages_sent=self.users.countSentMessages(userId),
            quota_used=user.plan_usage,
            quota_limit=limit if limit is not None else UNLIMITED_QUERIES,
            storage_used=self.users.storageBytes(userId),
        )

    def deleteAccount(self, userId: uuid.UUID, request: DeleteAccountDto) -> None:
        if not request.isConfirmed():
            raise InvalidRequestError(f"Confirmation string does not match '{DELETE_CONFIRMATION}'")
        # Connected accounts, emails and conversations go with the user (ON DELETE CASCADE).
        self.users.delete(self._requireUser(userId))
        self.session.commit()

    def _requireUser(self, userId: uuid.UUID) -> User:
        user = self.users.findById(userId)
        if user is None:
            raise NotFoundError("User not found")
        return user
