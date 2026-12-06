import logging
from datetime import datetime, timedelta, timezone

from app.core.database import Database
from app.core.exceptions import InvalidRequestError
from app.modules.accounts.repositories.connectedAccountRepository import ConnectedAccountRepository
from app.modules.jobs.models.job import Job, JobKind, JobStatus
from app.modules.jobs.repositories.jobRepository import JobRepository
from app.modules.mail.services.gmailSyncService import GmailSyncService
from app.modules.mail.services.gmailWatchService import GmailWatchService
from app.modules.push.services.importantMailPusher import ImportantMailPusher
from app.modules.telegram.services.importantMailNotifier import ImportantMailNotifier

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 5
RETRY_BASE_DELAY = timedelta(minutes=1)  # doubles after each failed attempt
STUCK_AFTER = timedelta(minutes=30)
ERROR_MAX_CHARS = 2000


class JobRunner:
    """Claims due jobs one at a time and runs them, retrying failures with backoff."""

    def __init__(self, database: Database):
        self.database = database

    def runNext(self) -> bool:
        """Run one due job. False when there was nothing to do."""
        with self.database.sessionScope() as session:
            job = JobRepository(session).claimNext(self._now())
            if job is None:
                return False
            job.status = JobStatus.RUNNING
            job.attempts += 1
            job.started_at = self._now()
            claimed = Job(id=job.id, kind=job.kind, account_id=job.account_id, attempts=job.attempts)

        try:
            self._run(claimed)
        except InvalidRequestError as error:
            # Needs the user (e.g. reconnect the inbox): retrying cannot help.
            self._finish(claimed, JobStatus.FAILED, str(error))
        except Exception as error:
            logger.exception("Job %s (%s) failed", claimed.id, claimed.kind.value)
            self._retryOrFail(claimed, error)
        else:
            self._finish(claimed, JobStatus.DONE, None)
        return True

    def requeueStuck(self) -> int:
        with self.database.sessionScope() as session:
            jobs = JobRepository(session)
            stuck = jobs.listStuck(self._now() - STUCK_AFTER)
            for job in stuck:
                self._requeue(jobs, job, self._now(), "Worker stopped before finishing")
            return len(stuck)

    def _run(self, job: Job) -> None:
        with self.database.sessionScope() as session:
            account = ConnectedAccountRepository(session).findById(job.account_id)
            if account is None or not account.is_active:
                return
            if job.kind == JobKind.SYNC_ACCOUNT:
                sync = GmailSyncService(session)
                saved = sync.syncAccount(account)
                logger.info("Synced %d new emails for account %s", saved, account.id)
                ImportantMailNotifier(session).notify(account, sync.arrivedEmails)
                ImportantMailPusher(session).notify(account, sync.arrivedEmails)
            elif job.kind == JobKind.RENEW_WATCH:
                GmailWatchService(session).renewWatch(account)
            else:
                raise ValueError(f"No handler for job kind {job.kind}")

    def _retryOrFail(self, claimed: Job, error: Exception) -> None:
        if claimed.attempts >= MAX_ATTEMPTS:
            self._finish(claimed, JobStatus.FAILED, repr(error))
            return
        with self.database.sessionScope() as session:
            job = JobRepository(session).findById(claimed.id)
            if job is None:
                return
            runAfter = self._now() + RETRY_BASE_DELAY * 2 ** (claimed.attempts - 1)
            self._requeue(JobRepository(session), job, runAfter, repr(error))

    @staticmethod
    def _requeue(jobs: JobRepository, job: Job, runAfter: datetime, error: str) -> None:
        job.last_error = error[:ERROR_MAX_CHARS]
        if jobs.hasPending(job):
            # A newer request already queued the same work; let that one run.
            job.status = JobStatus.FAILED
            job.finished_at = datetime.now(timezone.utc)
            return
        job.status = JobStatus.PENDING
        job.run_after = runAfter

    def _finish(self, claimed: Job, status: JobStatus, error: str | None) -> None:
        with self.database.sessionScope() as session:
            job = JobRepository(session).findById(claimed.id)
            if job is None:
                return
            job.status = status
            job.last_error = error[:ERROR_MAX_CHARS] if error else None
            job.finished_at = self._now()

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)
