import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ProviderDisabledError
from app.modules.accounts.dto.accountDto import AccountSummaryDto, ExtendSyncDto, ProviderInfoDto
from app.modules.accounts.models.connectedAccount import MAX_SYNC_MONTHS, ConnectedAccount
from app.modules.accounts.models.provider import Provider
from app.modules.accounts.repositories.connectedAccountRepository import ConnectedAccountRepository
from app.modules.accounts.repositories.providerRepository import ProviderRepository
from app.modules.jobs.models.job import Job, JobKind, JobStatus
from app.modules.jobs.repositories.jobRepository import JobRepository
from app.modules.jobs.services.jobQueue import JobQueue
from app.modules.mail.services.gmailApiFactory import RECONNECT_MESSAGE
from app.modules.mail.services.gmailSyncService import GMAIL_PERMISSION_MESSAGE

USER_FACING_SYNC_ERRORS = {RECONNECT_MESSAGE, GMAIL_PERMISSION_MESSAGE}
SYNC_FAILED_MESSAGE = "The last sync failed. Recall will try again soon."


class AccountService:
    def __init__(self, session: Session):
        self.session = session
        self.accounts = ConnectedAccountRepository(session)
        self.providers = ProviderRepository(session)
        self.jobs = JobRepository(session)

    def listAccounts(self, userId: uuid.UUID) -> list[AccountSummaryDto]:
        accounts = self.accounts.listForUser(userId)
        latest = self.jobs.latestForAccounts(JobKind.SYNC_ACCOUNT, [account.id for account in accounts])
        return [self._summary(account, latest.get(account.id)) for account in accounts]

    def extendSync(self, userId: uuid.UUID, request: ExtendSyncDto) -> list[AccountSummaryDto]:
        """Widen the sync window of the user's active inboxes and sync the older months now."""
        months = min(request.months, MAX_SYNC_MONTHS)
        queue = JobQueue(self.session)
        for account in self.accounts.listActiveForUser(userId):
            if request.account_ids and account.id not in request.account_ids:
                continue
            if account.sync_months < months:
                account.sync_months = months
                queue.enqueueAccountSync(account.id)
        self.session.commit()
        return self.listAccounts(userId)

    @staticmethod
    def _summary(account: ConnectedAccount, job: Job | None) -> AccountSummaryDto:
        if job is None:
            return AccountSummaryDto.fromModel(account)
        firstTry = job.status == JobStatus.PENDING and job.attempts == 0
        isSyncing = job.status == JobStatus.RUNNING or firstTry
        failed = job.status == JobStatus.FAILED or (job.status == JobStatus.PENDING and not firstTry)
        syncError = None
        if failed and job.last_error:
            # Errors the user can act on are stored in words; anything else gets a general line.
            syncError = job.last_error if job.last_error in USER_FACING_SYNC_ERRORS else SYNC_FAILED_MESSAGE
        return AccountSummaryDto.fromModel(account, isSyncing, syncError)

    def listProviders(self) -> list[ProviderInfoDto]:
        return [ProviderInfoDto.fromModel(provider) for provider in self.providers.listAll()]

    def requireActiveProvider(self, key: str) -> Provider:
        """A provider the user is allowed to connect right now."""
        provider = self.providers.findByKey(key)
        if provider is None:
            raise NotFoundError(f"Provider '{key}' not found")
        if not provider.is_active:
            raise ProviderDisabledError(f"{provider.display_name} is not available yet")
        return provider

    def requireOwnedAccount(self, accountId: uuid.UUID, userId: uuid.UUID) -> ConnectedAccount:
        account = self.accounts.findOwned(accountId, userId)
        if account is None:
            raise NotFoundError("Account not found")
        return account

    def toggleAccount(self, accountId: uuid.UUID, userId: uuid.UUID) -> AccountSummaryDto:
        account = self.requireOwnedAccount(accountId, userId)
        account.is_active = not account.is_active
        self.session.commit()
        return AccountSummaryDto.fromModel(account)
