import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import settings
from app.modules.accounts.models.connectedAccount import ConnectedAccount
from app.modules.mail.services.gmailApiFactory import GmailApiFactory
from app.modules.mail.services.gmailMessageParser import GMAIL_USER

logger = logging.getLogger(__name__)

WATCHED_LABELS = ["INBOX"]
MILLISECONDS_PER_SECOND = 1000


class GmailWatchService:
    """Asks Gmail to publish inbox changes to our Pub/Sub topic.

    A watch lasts about seven days; the worker renews it before it lapses.
    """

    def __init__(self, session: Session):
        self.session = session
        self.gmailApis = GmailApiFactory()

    @staticmethod
    def isEnabled() -> bool:
        return bool(settings.gmail_pubsub_topic)

    def renewWatch(self, account: ConnectedAccount) -> None:
        if not self.isEnabled():
            return
        request = {"topicName": settings.gmail_pubsub_topic, "labelIds": WATCHED_LABELS, "labelFilterBehavior": "INCLUDE"}
        response = self.gmailApis.forAccount(account).users().watch(userId=GMAIL_USER, body=request).execute()
        account.watch_expires_at = datetime.fromtimestamp(int(response["expiration"]) / MILLISECONDS_PER_SECOND, timezone.utc)
        logger.info("Gmail watch for account %s renewed until %s", account.id, account.watch_expires_at)
