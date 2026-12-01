import logging
from datetime import datetime, timedelta, timezone

from app.core.database import Database
from app.modules.accounts.repositories.connectedAccountRepository import ConnectedAccountRepository
from app.modules.jobs.services.jobQueue import JobQueue

logger = logging.getLogger(__name__)

# Gmail watches last about 7 days; renew a day early.
WATCH_RENEW_AHEAD = timedelta(days=1)


class SyncScheduler:
    """Queues a sync of every active inbox, so mail arrives without the user asking,
    and renews Gmail push watches that are about to lapse."""

    def __init__(self, database: Database):
        self.database = database

    def enqueueActiveAccounts(self) -> int:
        with self.database.sessionScope() as session:
            accounts = ConnectedAccountRepository(session).listAllActive()
            queue = JobQueue(session)
            queued = queue.enqueueAccountSyncs(accounts)
            renewBefore = datetime.now(timezone.utc) + WATCH_RENEW_AHEAD
            queue.enqueueWatchRenewals(
                [account for account in accounts if account.watch_expires_at is None or account.watch_expires_at < renewBefore]
            )
        logger.info("Scheduled sync: queued %d of %d active accounts", queued, len(accounts))
        return queued
