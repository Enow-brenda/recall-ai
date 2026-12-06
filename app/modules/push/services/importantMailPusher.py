import logging
from email.utils import parseaddr

from sqlalchemy.orm import Session

from app.core.config import settings
from app.modules.accounts.models.connectedAccount import ConnectedAccount
from app.modules.mail.models.email import Email
from app.modules.push.repositories.pushSubscriptionRepository import PushSubscriptionRepository
from app.modules.push.services.webPushClient import PushSubscriptionGoneError, WebPushClient
from app.modules.telegram.alertCategories import DEFAULT_ALERT_CATEGORIES, parseCategories
from app.modules.telegram.repositories.telegramLinkRepository import TelegramLinkRepository
from app.modules.telegram.services.importantMailNotifier import ImportantMailNotifier
from app.modules.telegram.services.telegramFormatter import TelegramFormatter

logger = logging.getLogger(__name__)

MAX_PUSHES_PER_SYNC = 5
TITLE_CHARS = 80
BODY_CHARS = 160
CHAT_PATH = "/chat"


class ImportantMailPusher:
    """A push notification on each of the user's devices for important new mail.

    "Important" follows the user's alert choices (categories, people, topics),
    the same ones as Telegram alerts; defaults when they never chose.
    """

    def __init__(self, session: Session, client: WebPushClient | None = None):
        self.session = session
        self.client = client or WebPushClient()
        self.subscriptions = PushSubscriptionRepository(session)

    def notify(self, account: ConnectedAccount, emails: list[Email]) -> int:
        """Notifications sent (counting each device). Never raises: the inbox sync must not fail."""
        if not emails or not settings.webPushEnabled():
            return 0
        devices = self.subscriptions.listForUser(account.user_id)
        if not devices:
            return 0
        # Each device's own switch decides; the Telegram alerts switch does not apply here.
        link = TelegramLinkRepository(self.session).findForUser(account.user_id)
        categories = parseCategories(link.alert_categories if link else DEFAULT_ALERT_CATEGORIES)
        senders = list(link.important_senders or []) if link else []
        topics = list(link.important_topics or []) if link else []
        important = sorted(
            (email for email in emails if ImportantMailNotifier.isImportant(email, categories, senders=senders, topics=topics)),
            key=lambda email: email.sent_at.timestamp(),
        )[:MAX_PUSHES_PER_SYNC]

        sent = 0
        for device in devices:
            try:
                for email in important:
                    self.client.send(device, self.payload(account, email))
                    sent += 1
            except PushSubscriptionGoneError:
                self.subscriptions.delete(device)
            except Exception:
                logger.exception("Push notification failed for user %s", account.user_id)
        self.session.commit()
        return sent

    @staticmethod
    def payload(account: ConnectedAccount, email: Email) -> dict:
        name, address = parseaddr(email.sender or "")
        sender = TelegramFormatter.shorten(name or address or "Unknown sender", TITLE_CHARS)
        return {
            "title": sender,
            "body": TelegramFormatter.shorten(email.subject or "(no subject)", BODY_CHARS),
            "tag": f"email-{email.id}",
            "url": CHAT_PATH,
            "account": account.display_label,
        }
