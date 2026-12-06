import logging
import uuid
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from email.utils import parseaddr
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import Database
from app.modules.accounts.repositories.connectedAccountRepository import ConnectedAccountRepository
from app.modules.chat.models.llmUsage import LlmPurpose
from app.modules.chat.repositories.llmUsageRepository import LlmUsageRepository
from app.modules.chat.services.llmService import LlmService, LlmSource
from app.modules.mail.models.email import Email
from app.modules.mail.repositories.emailRepository import EmailRepository
from app.modules.telegram.alertCategories import (
    DEFAULT_ALERT_CATEGORIES,
    AlertCategory,
    emailMatches,
    isMailingList,
    parseCategories,
)
from app.modules.telegram.models.telegramLink import DEFAULT_TIME_ZONE, TelegramLink
from app.modules.telegram.repositories.telegramLinkRepository import TelegramLinkRepository
from app.modules.telegram.services.importantMailNotifier import ImportantMailNotifier
from app.modules.telegram.services.telegramClient import TelegramChatBlockedError, TelegramClient, TelegramError
from app.modules.telegram.services.telegramFormatter import TelegramFormatter

logger = logging.getLogger(__name__)

DIGEST_WINDOW = timedelta(hours=24)
# A digest missed by more than this (worker down, or switched on later in the day) waits for tomorrow.
DIGEST_GRACE = timedelta(hours=3)
MAX_DIGEST_EMAILS = 300
MAX_IMPORTANT_LISTED = 8
MAX_SUMMARY_SOURCES = 15
SUMMARY_SNIPPET_CHARS = 400
SENDER_CHARS = 60
SUBJECT_CHARS = 90
SUMMARY_CHARS = 1500
DATE_FORMAT = "%a %d %b"

NO_MAIL_TEXT = "No new mail in the last 24 hours. Enjoy the quiet."


def zoneFor(name: str | None) -> ZoneInfo:
    """The user's time zone; UTC when it is unknown."""
    try:
        return ZoneInfo(name or DEFAULT_TIME_ZONE)
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo(DEFAULT_TIME_ZONE)


@dataclass
class DailyDigest:
    """What a digest says, before it is formatted for Telegram or the web chat."""

    day: str
    total: int
    accounts: list[tuple[str, int]] = field(default_factory=list)  # per inbox, when there are several
    summary: str = ""  # the AI's note; empty when it was unavailable
    important: list[Email] = field(default_factory=list)
    bulk: list[str] = field(default_factory=list)  # "3 newsletters", "1 promotion"


class DailyDigestService:
    """Builds and sends the once-a-day Telegram summary of a user's new mail."""

    def __init__(self, session: Session, client: TelegramClient | None = None, llm: LlmService | None = None):
        self.session = session
        self.client = client or TelegramClient()
        self.llm = llm or LlmService()
        self.links = TelegramLinkRepository(session)

    def sendDue(self, now: datetime | None = None) -> int:
        """Send every digest whose hour has come today. Digests sent."""
        if not settings.telegramEnabled():
            return 0
        now = now or datetime.now(timezone.utc)
        sent = 0
        for link in self.links.listDigestSubscribers():
            if self.isDue(link, now):
                # Marked first: a crash mid-send must not send it again every few minutes.
                link.digest_sent_at = now
                self.session.commit()
                sent += self.send(link, now)
        return sent

    def send(self, link: TelegramLink, now: datetime | None = None) -> bool:
        """Send the digest now. Never raises."""
        now = now or datetime.now(timezone.utc)
        try:
            text = self.build(link, now)
        except Exception:
            logger.exception("Could not build the digest for user %s", link.user_id)
            return False
        try:
            self.client.sendMessage(link.chat_id, text)
            return True
        except TelegramChatBlockedError:
            logger.info("Telegram chat of user %s is gone; unlinking it", link.user_id)
            self.links.delete(link)
            self.session.commit()
        except TelegramError:
            logger.exception("Daily digest failed for user %s", link.user_id)
        return False

    @staticmethod
    def isDue(link: TelegramLink, now: datetime) -> bool:
        local = now.astimezone(zoneFor(link.time_zone))
        scheduledAt = local.replace(hour=link.digest_hour, minute=0, second=0, microsecond=0)
        if local < scheduledAt or local - scheduledAt > DIGEST_GRACE:
            return False
        return link.digest_sent_at is None or link.digest_sent_at < scheduledAt

    def build(self, link: TelegramLink, now: datetime) -> str:
        return self.formatTelegram(self.collect(link.user_id, link, now))

    def collect(self, userId: uuid.UUID, link: TelegramLink | None, now: datetime) -> DailyDigest:
        """The last 24 hours of inbox mail. Without a Telegram link, the default alert choices apply."""
        emails = [
            email
            for email in EmailRepository(self.session).listInboxSince(userId, now - DIGEST_WINDOW, MAX_DIGEST_EMAILS)
            if email.sender_authenticated is not False
        ]
        digest = DailyDigest(day=now.astimezone(zoneFor(link.time_zone if link else None)).strftime(DATE_FORMAT), total=len(emails))
        if not emails:
            return digest

        categories = parseCategories(link.alert_categories if link else DEFAULT_ALERT_CATEGORIES)
        senders = list(link.important_senders or []) if link else []
        topics = list(link.important_topics or []) if link else []
        digest.important = [
            email
            for email in emails
            if ImportantMailNotifier.isImportant(email, categories, now=now, senders=senders, topics=topics)
        ]
        personal = [email for email in emails if emailMatches(email, AlertCategory.PERSONAL)]
        digest.accounts = self.accountCounts(userId, emails)
        digest.summary = self.summarize(digest.important or personal)
        LlmUsageRepository(self.session).record(userId, LlmPurpose.DIGEST, self.llm)
        digest.bulk = self.bulkCounts(emails)
        return digest

    @classmethod
    def formatTelegram(cls, digest: DailyDigest) -> str:
        lines = [f"☀️ <b>Your daily digest</b> · {digest.day}"]
        if not digest.total:
            return "\n".join([*lines, "", NO_MAIL_TEXT])
        lines.append(f"<b>{cls.plural(digest.total, 'new email')}</b> in the last 24 hours")
        lines += [f"· {TelegramClient.escape(label)}: {count}" for label, count in digest.accounts]
        if digest.summary:
            lines += ["", "<b>What needs you</b>", TelegramClient.escape(digest.summary)]
        if digest.important:
            lines += ["", f"<b>Important ({len(digest.important)})</b>"]
            lines += [cls.emailLine(email) for email in digest.important[:MAX_IMPORTANT_LISTED]]
            extra = len(digest.important) - MAX_IMPORTANT_LISTED
            if extra > 0:
                lines.append(f"…and {extra} more")
        if digest.bulk:
            lines += ["", "📰 " + " · ".join(digest.bulk)]
        return "\n".join(lines)

    def accountCounts(self, userId: uuid.UUID, emails: list[Email]) -> list[tuple[str, int]]:
        """(Inbox label, emails), only when the user has more than one inbox."""
        counts = Counter(email.account_id for email in emails)
        if len(counts) < 2:
            return []
        labels = {account.id: account.display_label for account in ConnectedAccountRepository(self.session).listForUser(userId)}
        return [(labels.get(accountId, "Inbox"), count) for accountId, count in counts.most_common()]

    def summarize(self, emails: list[Email]) -> str:
        """The AI's take on what needs the user; empty when the AI is unavailable."""
        sources = [
            LlmSource(
                subject=email.subject,
                sender=email.sender,
                sentAt=email.sent_at.isoformat() if email.sent_at else "",
                snippet=TelegramFormatter.shorten(ImportantMailNotifier.plainText(email.raw_body), SUMMARY_SNIPPET_CHARS),
            )
            for email in emails[:MAX_SUMMARY_SOURCES]
        ]
        try:
            return self.cleanSummary(self.llm.summarizeDigest(sources)) if sources else ""
        except Exception:
            logger.warning("Digest summary unavailable; sending the digest without it", exc_info=True)
            return ""

    @staticmethod
    def cleanSummary(text: str) -> str:
        """One line per point, as the AI wrote them, within SUMMARY_CHARS."""
        lines = [" ".join(line.split()) for line in (text or "").splitlines()]
        kept, used = [], 0
        for line in filter(None, lines):
            if used + len(line) > SUMMARY_CHARS:
                break
            kept.append(line)
            used += len(line)
        return "\n".join(kept)

    @staticmethod
    def emailLine(email: Email) -> str:
        name, address = parseaddr(email.sender or "")
        sender = TelegramFormatter.shorten(name or address or "Unknown sender", SENDER_CHARS)
        subject = TelegramFormatter.shorten(email.subject or "(no subject)", SUBJECT_CHARS)
        url = ImportantMailNotifier.gmailUrl(email)
        return f'• <b>{TelegramClient.escape(sender)}</b> · <a href="{url}">{TelegramClient.escape(subject)}</a>'

    @classmethod
    def bulkCounts(cls, emails: list[Email]) -> list[str]:
        """How much of the day's mail was bulk: newsletters, promotions, social."""
        parts = [
            (sum(isMailingList(email) for email in emails), "newsletter"),
            (sum(emailMatches(email, AlertCategory.PROMOTIONS) for email in emails), "promotion"),
            (sum(emailMatches(email, AlertCategory.SOCIAL) for email in emails), "social update"),
        ]
        return [cls.plural(count, noun) for count, noun in parts if count]

    @staticmethod
    def plural(count: int, noun: str) -> str:
        return f"{count} {noun}" if count == 1 else f"{count} {noun}s"


class DailyDigestScheduler:
    """Run by the worker every few minutes: sends the digests that are due."""

    def __init__(self, database: Database):
        self.database = database

    def sendDue(self) -> int:
        with self.database.sessionScope() as session:
            sent = DailyDigestService(session).sendDue()
        if sent:
            logger.info("Sent %d daily digests", sent)
        return sent
