import logging

from googleapiclient.errors import HttpError
from sqlalchemy.orm import Session

from app.core.config import settings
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


class GmailSyncService:
    """Brings a connected Gmail account's messages into the database.

    The first sync reads the newest `max_sync_messages`. After that, Gmail's
    history (from the stored `history_id`) gives only what arrived since.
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
        gmailApi = self.gmailApis.forAccount(account)
        changes = self._historySince(gmailApi, account.history_id) if account.history_id else None
        if changes is None:
            # Read the mailbox position first, so mail arriving during the
            # full listing is picked up by the next incremental sync.
            historyId = self._currentHistoryId(gmailApi)
            messageIds = self._listMessageIds(gmailApi, settings.max_sync_messages)
        else:
            messageIds, historyId = changes
        incremental = changes is not None
        self.arrivedEmails = []
        stored = self.emails.findStoredExternalIds(account.id, messageIds)
        newIds = [messageId for messageId in messageIds if messageId not in stored]

        # End the read transaction before the slow fetch loop; servers drop
        # connections left idle inside a transaction.
        self.session.commit()

        saved = 0
        for start in range(0, len(newIds), SAVE_CHUNK_SIZE):
            savedEmails = self._saveMessages(account, gmailApi, newIds[start : start + SAVE_CHUNK_SIZE])
            saved += len(savedEmails)
            if incremental:
                self.arrivedEmails += savedEmails
        account.history_id = historyId
        self.session.commit()
        return saved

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

    def _listMessageIds(self, gmailApi, limit: int) -> list[str]:
        """Newest-first message ids, following Gmail's pages up to `limit`."""
        messageIds: list[str] = []
        pageToken = None
        while len(messageIds) < limit:
            page = (
                gmailApi.users()
                .messages()
                .list(userId=GMAIL_USER, maxResults=min(GMAIL_PAGE_SIZE, limit - len(messageIds)), pageToken=pageToken)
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
