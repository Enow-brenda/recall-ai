import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Index, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import ModelBase
from app.core.enumValues import enumValues


class JobKind(str, enum.Enum):
    SYNC_ACCOUNT = "sync_account"
    RENEW_WATCH = "renew_watch"


class JobStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


class Job(ModelBase):
    """A unit of background work, claimed and run by the worker process."""

    __tablename__ = "jobs"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))
    kind: Mapped[JobKind] = mapped_column(
        Enum(JobKind, name="job_kind", create_type=True, values_callable=enumValues), nullable=False
    )
    status: Mapped[JobStatus] = mapped_column(
        Enum(JobStatus, name="job_status", create_type=True, values_callable=enumValues),
        default=JobStatus.PENDING,
        server_default=JobStatus.PENDING.value,
        nullable=False,
    )
    account_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("connected_accounts.id", ondelete="CASCADE"))
    attempts: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    last_error: Mapped[str | None] = mapped_column(Text())
    run_after: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        # One waiting job per kind and account: asking twice does not queue twice.
        Index(
            "uq_jobs_pending_kind_account",
            "kind",
            "account_id",
            unique=True,
            postgresql_where=text("status = 'pending'"),
        ),
        Index("ix_jobs_pending_run_after", "run_after", postgresql_where=text("status = 'pending'")),
    )
