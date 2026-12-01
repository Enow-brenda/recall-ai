from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.exceptions import QuotaExceededError
from app.modules.users.models.user import User


class UsageService:
    """Daily question quota: reset at the UTC day boundary, charge per answer."""

    def __init__(self, session: Session):
        self.session = session

    def resetIfNewDay(self, user: User, now: datetime | None = None) -> bool:
        now = now or datetime.now(timezone.utc)
        if user.last_plan_reset is None or user.last_plan_reset.date() < now.date():
            user.plan_usage = 0
            user.last_plan_reset = now
            self.session.commit()
            return True
        return False

    def ensureQuotaLeft(self, user: User) -> None:
        limit = user.dailyLimit()
        if limit is None:
            return
        self.resetIfNewDay(user)
        if user.plan_usage >= limit:
            raise QuotaExceededError()

    def recordQuestion(self, user: User) -> None:
        user.plan_usage += 1
        self.session.commit()
