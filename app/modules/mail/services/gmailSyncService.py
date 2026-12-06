import logging
from datetime import datetime, timedelta, timezone

from googleapiclient.errors import HttpError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import InvalidRequestError
from app.modules.accounts.models.connectedAccount import ConnectedAccount
from app.modules.mail.models.email import Email
from app.modules.mail.repositories.emailRepository import EmailRepository
from app.modules.mail.services.emailEmbedder import EmailEmbedder
from app.modules.mail.services.gmailApiFactory import GmailApiFactory
from app.modules.mail.services.gmailMessageParser import GMAIL_USER, GmailMessageParser

logger = logging.getLogger(__name__)

GMAIL_PAGE_SIZE = 100  # Gmail returns at most this many ids per page
SAVE_CHUNK_SIZE = 20  # messages fetched, embedded and committed together
HISTORY_TYPES = ["messageAdded"]
SKIPPED_LABELS = {"SPAM", "TRASH"}  # messages.list leaves these out too
HTTP_NOT_FOUND = 404
HTTP_FORBIDDEN = 403
INSUFFICIENT_SCOPE_TEXT = "insufficient authentication scopes"
GMAIL_PERMISSION_MESSAGE = "Recall can't read this Gmail. Reconnect it and tick \"Read your email\" on Google's screen"
DAYS_PER_MONTH = 30


class GmailSyncService:
    """Brings a connected Gmail account's messages into the database.

    The first sync reads the account's last `sync_months` months (at most
    `max_sync_messages`). After that, Gmail's history (from the stored
    `history_id`) gives only what arrived since. When the user widens the
    window, the next sync also fetches the older months.
    """

    def __init__(self, session: Session):
        self.session = session
        self.emails = EmailRepository(session)
        self.parser = GmailMessageParser()
        self.embedder = EmailEmbedder()
        self.gmailApis = GmailApiFactory()
        # Emails saved by an incremental sync (mail that just arrived), for alerts.
        # Empty after a full sync, which reads old mail.
        self.arrivedEmails: list[Email] = []

    def syncAccount(self, account: ConnectedAccount) -> int:
        """Store the messages not stored yet. Each chunk is committed as it is
        saved, so an interrupted sync keeps what it already finished."""
        try:
            return self._sync(account)
        except HttpError as error:
            if error.resp.status == HTTP_FORBIDDEN and INSUFFICIENT_SCOPE_TEXT in str(error).lower():
                # Gmail access was left unticked on Google's consent screen: retrying cannot help.
                raise InvalidRequestError(GMAIL_PERMISSION_MESSAGE) from None
            raise

    def _sync(self, account: ConnectedAccount) -> int:
        gmailApi = self.gmailApis.forAccount(account)
        windowStart = self.windowStart(account.sync_months)
        changes = self._historySince(gmailApi, account.history_id) if account.history_id else None
        olderIds: list[str] = []
        if changes is None:
            # Read the mailbox position first, so mail arriving during the
            # full listing is picked up by the next incremental sync.
            historyId = self._currentHistoryId(gmailApi)
            messageIds = self._listMessageIds(gmailApi, settings.max_sync_messages, self._windowQuery(windowStart, None))
        else:
            messageIds, historyId = changes
            if account.synced_since is None or windowStart < account.synced_since:
                # The user asked to look further back: fetch the months before what is stored.
                query = self._windowQuery(windowStart, account.synced_since)
                olderIds = self._listMessageIds(gmailApi, settings.max_sync_messages, query)
        incremental = changes is not None
        self.arrivedEmails = []
        newIds = self._unstoredIds(account, messageIds)
        newOlderIds = [messageId for messageId in self._unstoredIds(account, olderIds) if messageId not in newIds]

        # End the read transaction before the slow fetch loop; servers drop
        # connections left idle inside a transaction.
        self.session.commit()

        saved = 0
        for ids, arrived in ((newIds, incremental), (newOlderIds, False)):
            for start in range(0, len(ids), SAVE_CHUNK_SIZE):
                savedEmails = self._saveMessages(account, gmailApi, ids[start : start + SAVE_CHUNK_SIZE])
                saved += len(savedEmails)
                if arrived:
                    self.arrivedEmails += savedEmails
        account.history_id = historyId
        account.synced_since = windowStart if account.synced_since is None else min(account.synced_since, windowStart)
        self.session.commit()
        return saved

    @staticmethod
    def windowStart(months: int) -> datetime:
        """The oldest date a sync reaches back to, `months` months ago."""
        return datetime.now(timezone.utc) - timedelta(days=DAYS_PER_MONTH * months)

    @staticmethod
    def _windowQuery(after: datetime, before: datetime | None) -> str:
        """A Gmail search for mail between two moments (epoch seconds)."""
        query = f"after:{int(after.timestamp())}"
        if before is not None:
            query += f" before:{int(before.timestamp())}"
        return query

    def _unstoredIds(self, account: ConnectedAccount, messageIds: list[str]) -> list[str]:
        stored = self.emails.findStoredExternalIds(account.id, messageIds)
        return [messageId for messageId in messageIds if messageId not in stored]

    def _saveMessages(self, account: ConnectedAccount, gmailApi, messageIds: list[str]) -> list[Email]:
        emails: list[Email] = []
        for messageId in messageIds:
            raw = self._fetchMessage(gmailApi, messageId)
            if raw is not None:
                emails.append(self.parser.parse(account.user_id, account.id, messageId, raw, gmailApi))
        self.embedder.embedAll(emails)
        saved = self.emails.addNew(emails)
        self.session.commit()
        return saved

    def _listMessageIds(self, gmailApi, limit: int, query: str) -> list[str]:
        """Newest-first ids of messages matching `query`, following Gmail's pages up to `limit`."""
        messageIds: list[str] = []
        pageToken = None
        while len(messageIds) < limit:
            page = (
                gmailApi.users()
                .messages()
                .list(
                    userId=GMAIL_USER,
                    q=query,
                    maxResults=min(GMAIL_PAGE_SIZE, limit - len(messageIds)),
                    pageToken=pageToken,
                )
                .execute()
            )
            messageIds += [message["id"] for message in page.get("messages", [])]
            pageToken = page.get("nextPageToken")
            if not pageToken:
                break
        return messageIds

    def _historySince(self, gmailApi, startHistoryId: str) -> tuple[list[str], str] | None:
        """Ids of messages added since `startHistoryId`, and the new position.

        None when Gmail no longer has that history (about a week old): the
        caller falls back to a full sync.
        """
        messageIds: dict[str, None] = {}  # ordered set
        historyId = startHistoryId
        pageToken = None
        while True:
            try:
                page = (
                    gmailApi.users()
                    .history()
                    .list(userId=GMAIL_USER, startHistoryId=startHistoryId, historyTypes=HISTORY_TYPES, pageToken=pageToken)
                    .execute()
                )
            except HttpError as error:
                if error.resp.status == HTTP_NOT_FOUND:
                    return None
                raise
            for record in page.get("history", []):
                for added in record.get("messagesAdded", []):
                    message = added["message"]
                    if not SKIPPED_LABELS & set(message.get("labelIds", [])):
                        messageIds[message["id"]] = None
            historyId = page.get("historyId", historyId)
            pageToken = page.get("nextPageToken")
            if not pageToken or len(messageIds) >= settings.max_sync_messages:
                return list(messageIds)[: settings.max_sync_messages], str(historyId)

    @staticmethod
    def _currentHistoryId(gmailApi) -> str:
        return str(gmailApi.users().getProfile(userId=GMAIL_USER).execute()["historyId"])

    @staticmethod
    def _fetchMessage(gmailApi, messageId: str) -> dict | None:
        try:
            return gmailApi.users().messages().get(userId=GMAIL_USER, id=messageId).execute()
        except HttpError as error:
            if error.resp.status == HTTP_NOT_FOUND:
                return None  # deleted between listing and fetching
            raise
