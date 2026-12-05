import html
import logging
import re
from datetime import datetime, timedelta, timezone
from email.utils import parseaddr

from sqlalchemy.orm import Session

from app.core.config import settings
from app.modules.accounts.models.connectedAccount import ConnectedAccount
from app.modules.mail.models.email import Email
from app.modules.telegram.alertCategories import AlertCategory, emailMatches, parseCategories
from app.modules.telegram.alertInterests import senderMatches, topicMatches
from app.modules.telegram.repositories.telegramLinkRepository import TelegramLinkRepository
from app.modules.telegram.services.telegramClient import TelegramChatBlockedError, TelegramClient, TelegramError
from app.modules.telegram.services.telegramFormatter import TelegramFormatter

logger = logging.getLogger(__name__)

INBOX_LABEL = "INBOX"
MAX_AGE = timedelta(days=2)  # old mail moved back into the inbox is not "new"
MAX_ALERTS_PER_SYNC = 5
SNIPPET_CHARS = 220
SENDER_CHARS = 80
SUBJECT_CHARS = 160
TAG_PATTERN = re.compile(r"<[^>]+>")
GMAIL_MESSAGE_URL = "https://mail.google.com/mail/u/0/#all/{external_id}"
OPEN_IN_GMAIL = "Open in Gmail"


class ImportantMailNotifier:
    """Sends a Telegram message for each important email that just arrived.

    Each user picks the kinds of mail they care about (AlertCategory, default:
    what Gmail labels Important). Mail whose sender failed authentication, or
    that skipped the inbox, never alerts.
    """

    def __init__(self, session: Session, client: TelegramClient | None = None):
        self.session = session
        self.client = client or TelegramClient()
        self.links = TelegramLinkRepository(session)

    def notify(self, account: ConnectedAccount, emails: list[Email]) -> int:
        """Alerts sent. Never raises: a failed alert must not fail the inbox sync."""
        if not emails or not settings.telegramEnabled():
            return 0
        link = self.links.findForUser(account.user_id)
        if link is None or not link.isLinked() or not link.alerts_enabled:
            return 0
        categories = parseCategories(link.alert_categories)
        senders, topics = list(link.important_senders or []), list(link.important_topics or [])
        important = sorted(
            (email for email in emails if self.isImportant(email, categories, senders=senders, topics=topics)),
            key=lambda email: email.sent_at.timestamp(),
        )
        if not important:
            return 0
        sent = 0
        try:
            for email in important[:MAX_ALERTS_PER_SYNC]:
                self.client.sendMessage(link.chat_id, self.formatAlert(account, email), [(OPEN_IN_GMAIL, self.gmailUrl(email))])
                sent += 1
            extra = len(important) - MAX_ALERTS_PER_SYNC
            if extra > 0:
                self.client.sendMessage(link.chat_id, f"…and {extra} more important emails in {TelegramClient.escape(account.display_label)}.")
        except TelegramChatBlockedError:
            logger.info("Telegram chat of user %s is gone; unlinking it", account.user_id)
            self.links.delete(link)
            self.session.commit()
        except TelegramError:
            logger.exception("Important-mail alert failed for user %s", account.user_id)
        return sent

    @staticmethod
    def isImportant(
        email: Email,
        categories: list[AlertCategory] | None = None,
        now: datetime | None = None,
        senders: list[str] | None = None,
        topics: list[str] | None = None,
    ) -> bool:
        """New inbox mail from an authenticated sender that is in one of `categories`,
        comes from one of the important `senders`, or is about one of `topics`."""
        if INBOX_LABEL not in (email.label_ids or []) or email.sender_authenticated is False:
            return False
        wanted = (
            any(emailMatches(email, category) for category in categories or [AlertCategory.IMPORTANT])
            or senderMatches(email, senders or [])
            or any(topicMatches(email, topic) for topic in topics or [])
        )
        if not wanted:
            return False
        if email.sent_at is None:
            return False
        sentAt = email.sent_at if email.sent_at.tzinfo else email.sent_at.replace(tzinfo=timezone.utc)
        return sentAt >= (now or datetime.now(timezone.utc)) - MAX_AGE

    @classmethod
    def formatAlert(cls, account: ConnectedAccount, email: Email) -> str:
        name, address = parseaddr(email.sender or "")
        sender = TelegramFormatter.shorten(name or address or "Unknown sender", SENDER_CHARS)
        subject = TelegramFormatter.shorten(email.subject or "(no subject)", SUBJECT_CHARS)
        snippet = TelegramFormatter.shorten(cls.plainText(email.raw_body), SNIPPET_CHARS)
        lines = [
            f"📬 <b>Important email</b> · {TelegramClient.escape(account.display_label)}",
            f"<b>{TelegramClient.escape(sender)}</b>",
            TelegramClient.escape(subject),
        ]
        if snippet:
            lines += ["", f"<i>{TelegramClient.escape(snippet)}</i>"]
        return "\n".join(lines)

    @staticmethod
    def plainText(body: str | None) -> str:
        return html.unescape(TAG_PATTERN.sub(" ", body or ""))

    @staticmethod
    def gmailUrl(email: Email) -> str:
        return GMAIL_MESSAGE_URL.format(external_id=email.external_id)
