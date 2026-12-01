import logging

import httpx
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from sqlalchemy.orm import Session

from app.core.exceptions import InvalidRequestError
from app.modules.accounts.models.connected_account import ConnectedAccount
from app.modules.auth.services.google_oauth_service import GoogleOAuthService
from app.modules.mail.repositories.email_repository import EmailRepository
from app.modules.mail.services.gmail_message_parser import GMAIL_USER, GmailMessageParser

logger = logging.getLogger(__name__)

GMAIL_SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
SYNC_BATCH_SIZE = 100  # newest messages fetched per sync
RECONNECT_MESSAGE = "Reconnect this account to continue syncing"


class GmailSyncService:
    """Fetches a connected Gmail account's newest messages into the database."""

    def __init__(self, session: Session):
        self.session = session
        self.emails = EmailRepository(session)
        self.parser = GmailMessageParser()
        self.google = GoogleOAuthService()

    def syncAccount(self, account: ConnectedAccount) -> int:
        gmailApi = build("gmail", "v1", credentials=Credentials(token=self._freshAccessToken(account), scopes=GMAIL_SCOPES))

        listing = gmailApi.users().messages().list(userId=GMAIL_USER, maxResults=SYNC_BATCH_SIZE).execute()
        messageIds = [message["id"] for message in listing.get("messages", [])]
        stored = self.emails.findStoredExternalIds(account.id, messageIds)

        # End the read transaction before the slow per-message fetch loop;
        # servers drop connections left idle inside a transaction.
        self.session.commit()

        newEmails = []
        for messageId in messageIds:
            if messageId in stored:
                continue
            raw = gmailApi.users().messages().get(userId=GMAIL_USER, id=messageId).execute()
            newEmails.append(self.parser.parse(account.user_id, account.id, messageId, raw, gmailApi))

        saved = self.emails.addAll(newEmails)
        self.session.commit()
        return saved

    def _freshAccessToken(self, account: ConnectedAccount) -> str:
        credentials = account.getCredentials()
        if credentials is None:
            raise InvalidRequestError(RECONNECT_MESSAGE)
        if credentials.isFresh():
            return credentials.access_token
        if not credentials.refresh_token:
            raise InvalidRequestError(RECONNECT_MESSAGE)
        try:
            tokens = self.google.refreshAccessToken(credentials.refresh_token)
        except httpx.HTTPStatusError:
            # invalid_grant: revoked or expired. Reconnecting heals it.
            logger.exception("Token refresh failed for account %s (%s)", account.id, account.account_identifier)
            raise InvalidRequestError(RECONNECT_MESSAGE) from None
        account.setCredentials(credentials.withNewAccessToken(tokens.access_token, tokens.expires_in))
        return tokens.access_token
