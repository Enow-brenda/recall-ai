import logging

import httpx
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from app.core.exceptions import InvalidRequestError
from app.modules.accounts.models.connectedAccount import ConnectedAccount
from app.modules.auth.services.googleOauthService import GoogleOAuthService

logger = logging.getLogger(__name__)

GMAIL_SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
RECONNECT_MESSAGE = "Reconnect this account to continue syncing"


class GmailApiFactory:
    """Builds a Gmail API client for a connected account, refreshing its token when needed.

    A refreshed token is written onto the account; the caller's session saves it.
    """

    def __init__(self):
        self.google = GoogleOAuthService()

    def forAccount(self, account: ConnectedAccount):
        credentials = Credentials(token=self._freshAccessToken(account), scopes=GMAIL_SCOPES)
        return build("gmail", "v1", credentials=credentials, cache_discovery=False)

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
