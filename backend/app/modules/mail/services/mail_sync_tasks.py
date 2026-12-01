import logging
import uuid

from app.core.database import database
from app.modules.accounts.models.connected_account import ConnectedAccount
from app.modules.accounts.repositories.connected_account_repository import ConnectedAccountRepository
from app.modules.mail.services.gmail_sync_service import GmailSyncService

logger = logging.getLogger(__name__)


class MailSyncTasks:
    """Background jobs that run after the response is sent.

    Each opens its own session (the request's is closed by then) and never
    raises: errors are logged, and the manual sync button is the retry path.
    """

    @staticmethod
    def syncActiveAccounts(userId: uuid.UUID) -> None:
        with database.sessionScope() as session:
            accountIds = [account.id for account in ConnectedAccountRepository(session).listActiveForUser(userId)]
        for accountId in accountIds:
            MailSyncTasks.syncAccountById(accountId)

    @staticmethod
    def syncAccountByIdentifier(userId: uuid.UUID, identifier: str) -> None:
        with database.sessionScope() as session:
            accounts = ConnectedAccountRepository(session).listActiveForUser(userId)
            match = next((account for account in accounts if account.account_identifier == identifier), None)
            accountId = match.id if match else None
        if accountId is not None:
            MailSyncTasks.syncAccountById(accountId)

    @staticmethod
    def syncAccountById(accountId: uuid.UUID) -> None:
        try:
            with database.sessionScope() as session:
                account: ConnectedAccount | None = ConnectedAccountRepository(session).findById(accountId)
                if account is None:
                    return
                saved = GmailSyncService(session).syncAccount(account)
                logger.info("Synced %d new emails for account %s", saved, accountId)
        except Exception:
            logger.exception("Background sync failed for account %s", accountId)
