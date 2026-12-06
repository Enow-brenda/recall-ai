import uuid
from datetime import datetime

from sqlalchemy import exists, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, aliased

from app.modules.jobs.models.job import Job, JobKind, JobStatus


class JobRepository:
    def __init__(self, session: Session):
        self.session = session

    def addIfNotPending(self, job: Job) -> bool:
        """Queue `job` unless the same kind is already waiting for that account."""
        try:
            with self.session.begin_nested():
                self.session.add(job)
            return True
        except IntegrityError:
            return False

    def claimNext(self, now: datetime) -> Job | None:
        """Lock the oldest due job; other workers skip it instead of waiting.

        A job whose account already has a running job waits, so one inbox is
        never synced twice at the same time.
        """
        running = aliased(Job)
        query = (
            select(Job)
            .where(
                Job.status == JobStatus.PENDING,
                Job.run_after <= now,
                ~exists().where(running.account_id == Job.account_id, running.status == JobStatus.RUNNING),
            )
            .order_by(Job.run_after)
            .limit(1)
            .with_for_update(skip_locked=True, of=Job)
        )
        return self.session.scalars(query).first()

    def listStuck(self, startedBefore: datetime) -> list[Job]:
        """Running jobs whose worker died before finishing them."""
        query = select(Job).where(Job.status == JobStatus.RUNNING, Job.started_at < startedBefore).with_for_update(
            skip_locked=True
        )
        return list(self.session.scalars(query))

    def hasPending(self, job: Job) -> bool:
        """Another job of the same kind is already waiting for the same account."""
        query = select(Job.id).where(
            Job.kind == job.kind, Job.account_id == job.account_id, Job.status == JobStatus.PENDING, Job.id != job.id
        )
        return self.session.scalars(query).first() is not None

    def findById(self, jobId: uuid.UUID) -> Job | None:
        return self.session.get(Job, jobId)

    def latestForAccounts(self, kind: JobKind, accountIds: list[uuid.UUID]) -> dict[uuid.UUID, Job]:
        """The newest job of `kind` for each account that has one."""
        if not accountIds:
            return {}
        query = (
            select(Job)
            .where(Job.kind == kind, Job.account_id.in_(accountIds))
            .order_by(Job.account_id, Job.created_at.desc())
            .distinct(Job.account_id)
        )
        return {job.account_id: job for job in self.session.scalars(query)}

    def listForAccount(self, accountId: uuid.UUID) -> list[Job]:
        return list(self.session.scalars(select(Job).where(Job.account_id == accountId).order_by(Job.created_at)))
