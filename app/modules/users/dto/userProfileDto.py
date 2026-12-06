import uuid
from datetime import datetime

from pydantic import BaseModel

from app.core.config import settings
from app.modules.users.models.plan import Plan
from app.modules.users.models.user import User


class PlanInfoDto(BaseModel):
    id: uuid.UUID
    name: str
    max_daily_queries: int
    memory_limit_gb: float

    @classmethod
    def fromModel(cls, plan: Plan) -> "PlanInfoDto":
        return cls(
            id=plan.id,
            name=plan.name,
            max_daily_queries=plan.max_daily_queries,
            memory_limit_gb=plan.memory_limit_gb,
        )


class UserProfileDto(BaseModel):
    id: uuid.UUID
    name: str | None
    primary_email: str
    profile_picture_url: str | None
    plan: PlanInfoDto
    plan_usage: int
    last_plan_reset: datetime
    created_at: datetime
    is_admin: bool = False

    @classmethod
    def fromModel(cls, user: User) -> "UserProfileDto":
        return cls(
            id=user.id,
            name=user.name,
            primary_email=user.primary_email,
            profile_picture_url=user.profile_picture_url,
            plan=PlanInfoDto.fromModel(user.plan),
            plan_usage=user.plan_usage,
            last_plan_reset=user.last_plan_reset,
            created_at=user.created_at,
            is_admin=settings.isAdminEmail(user.primary_email),
        )
