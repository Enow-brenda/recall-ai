import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import ModelBase
from app.modules.users.models.plan import Plan


class User(ModelBase):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    primary_email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    profile_picture_url: Mapped[str] = mapped_column(String(255), nullable=True)
    plan_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("plans.id", ondelete="RESTRICT"), nullable=True)
    plan_usage: Mapped[int] = mapped_column(Integer, default=0)
    last_plan_reset: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    plan: Mapped[Plan] = relationship()

    def dailyLimit(self) -> int | None:
        """Questions allowed per day, or None when unlimited / no plan."""
        if self.plan is None or self.plan.isUnlimited():
            return None
        return self.plan.max_daily_queries
