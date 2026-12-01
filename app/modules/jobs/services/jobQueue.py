import uuid

from sqlalchemy.orm import Session

from app.modules.accounts.models.connectedAccount import ConnectedAccount
from app.modules.jobs.models.job import Job, JobKind
from app.modules.jobs.repositories.jobRepository import JobRepository
from app.modules.mail.services.gmailWatchService import GmailWatchService


class JobQueue:
    """Hands work to the worker process. Jobs are saved with the caller's transaction."""

    def __init__(self, session: Session):
        self.jobs = JobRepository(session)

    def enqueueAccountSync(self, accountId: uuid.UUID) -> bool:
        return self.jobs.addIfNotPending(Job(kind=JobKind.SYNC_ACCOUNT, account_id=accountId))

    def enqueueAccountSyncs(self, accounts: list[ConnectedAccount]) -> int:
        return sum(self.enqueueAccountSync(account.id) for account in accounts)

    def enqueueWatchRenewals(self, accounts: list[ConnectedAccount]) -> int:
        """No-op unless real-time Gmail (a Pub/Sub topic) is configured."""
        if not GmailWatchService.isEnabled():
            return 0
        return sum(self.jobs.addIfNotPending(Job(kind=JobKind.RENEW_WATCH, account_id=account.id)) for account in accounts)

    def enqueueNewInboxes(self, accounts: list[ConnectedAccount]) -> None:
        """Right after sign-in or connect: sync now and start push updates."""
        self.enqueueAccountSyncs(accounts)
        self.enqueueWatchRenewals(accounts)
