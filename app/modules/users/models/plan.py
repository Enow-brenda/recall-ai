import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, Integer, Numeric, String, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import ModelBase

UNLIMITED_QUERIES = -1
FREE_PLAN_NAME = "free"
PRO_PLAN_NAME = "pro"


class Plan(ModelBase):
    """A subscription plan a user can be on."""

    __tablename__ = "plans"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    max_daily_queries: Mapped[int] = mapped_column(Integer)  # UNLIMITED_QUERIES = no limit
    memory_limit_gb: Mapped[float] = mapped_column(Numeric(6, 2))
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    def isUnlimited(self) -> bool:
        return self.max_daily_queries == UNLIMITED_QUERIES
