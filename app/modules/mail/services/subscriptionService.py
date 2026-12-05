import re
import uuid
from dataclasses import dataclass, field
from email.utils import parseaddr

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.modules.accounts.repositories.connectedAccountRepository import ConnectedAccountRepository
from app.modules.mail.dto.subscriptionDto import (
    SubscriptionDto,
    UnsubscribeOption,
    UnsubscribeOutcome,
    UnsubscribeRequestDto,
    UnsubscribeResultDto,
)
from app.modules.mail.models.email import Email
from app.modules.mail.models.unsubscribe import Unsubscribe, UnsubscribeMethod
from app.modules.mail.repositories.unsubscribeRepository import UnsubscribeRepository
from app.modules.mail.services.oneClickUnsubscriber import OneClickUnsubscriber

HEADER_ENTRY_PATTERN = re.compile(r"<([^>]+)>")
WEB_SCHEMES = ("https://", "http://")
MAILTO_SCHEME = "mailto:"


@dataclass
class UnsubscribeTargets:
    """What a List-Unsubscribe header offers."""

    webUrl: str | None = None
    mailto: str | None = None

    @classmethod
    def parse(cls, header: str | None) -> "UnsubscribeTargets":
        targets = cls()
        for entry in HEADER_ENTRY_PATTERN.findall(header or ""):
            value = "".join(entry.split())  # headers may be folded across lines
            lower = value.lower()
            if lower.startswith(WEB_SCHEMES) and targets.webUrl is None:
                targets.webUrl = value
            elif lower.startswith(MAILTO_SCHEME) and targets.mailto is None:
                targets.mailto = value
        return targets


@dataclass
class SenderGroup:
    """The mailing-list emails one sender sent to one inbox (newest first)."""

    accountId: uuid.UUID
    address: str
    emails: list[Email] = field(default_factory=list)

    @property
    def latest(self) -> Email:
        return self.emails[0]

    def option(self) -> UnsubscribeOption:
        targets = UnsubscribeTargets.parse(self.latest.list_unsubscribe)
        # RFC 8058 asks for a DKIM-signed message before trusting one-click.
        oneClick = self.latest.list_unsubscribe_one_click and self.latest.sender_authenticated is not False
        if targets.webUrl and targets.webUrl.lower().startswith("https://") and oneClick:
            return UnsubscribeOption.ONE_CLICK
        if targets.webUrl:
            return UnsubscribeOption.LINK
        if targets.mailto:
            return UnsubscribeOption.MAILTO
        return UnsubscribeOption.NONE


class SubscriptionService:
    """Lists the mailing lists in a user's inboxes and unsubscribes from them."""

    def __init__(self, session: Session, unsubscriber: OneClickUnsubscriber | None = None):
        self.session = session
        self.unsubscribes = UnsubscribeRepository(session)
        self.accounts = ConnectedAccountRepository(session)
        self.unsubscriber = unsubscriber or OneClickUnsubscriber()

    def listForUser(self, userId: uuid.UUID) -> list[SubscriptionDto]:
        groups = self._groups(userId)
        done = {(item.account_id, item.sender_address): item for item in self.unsubscribes.listForUser(userId)}
        labels = {account.id: account.display_label for account in self.accounts.listForUser(userId)}
        subscriptions = [self._toDto(group, labels.get(group.accountId), done.get((group.accountId, group.address))) for group in groups]
        # Still subscribed first, the noisiest senders on top.
        return sorted(subscriptions, key=lambda item: (item.unsubscribed_at is not None, -item.email_count, item.sender_address))

    def unsubscribe(self, userId: uuid.UUID, request: UnsubscribeRequestDto) -> UnsubscribeResultDto:
        account = self.accounts.findOwned(request.account_id, userId)
        if account is None:
            raise NotFoundError("Account not found")
        address = request.sender_address.strip().lower()
        group = next((group for group in self._groups(userId, account.id) if group.address == address), None)
        if group is None:
            raise NotFoundError("No mailing list from this sender")

        targets = UnsubscribeTargets.parse(group.latest.list_unsubscribe)
        option = group.option()
        if option == UnsubscribeOption.ONE_CLICK and self.unsubscriber.unsubscribe(targets.webUrl):
            outcome, method, url = UnsubscribeOutcome.UNSUBSCRIBED, UnsubscribeMethod.ONE_CLICK, None
        elif targets.webUrl:
            # No one-click, or it failed: the sender's own page finishes the job.
            outcome, method, url = UnsubscribeOutcome.OPEN_LINK, UnsubscribeMethod.LINK, targets.webUrl
        elif targets.mailto:
            outcome, method, url = UnsubscribeOutcome.OPEN_MAILTO, UnsubscribeMethod.MAILTO, targets.mailto
        else:
            raise NotFoundError("This sender gives no way to unsubscribe")

        record = self.unsubscribes.find(account.id, address) or self.unsubscribes.add(
            Unsubscribe(user_id=userId, account_id=account.id, sender_address=address, method=method)
        )
        record.method = method
        record.target = targets.webUrl if method != UnsubscribeMethod.MAILTO else targets.mailto
        self.session.commit()
        return UnsubscribeResultDto(
            outcome=outcome, url=url, subscription=self._toDto(group, account.display_label, record)
        )

    def _groups(self, userId: uuid.UUID, accountId: uuid.UUID | None = None) -> list[SenderGroup]:
        groups: dict[tuple[uuid.UUID, str], SenderGroup] = {}
        for email in self.unsubscribes.listMailingListEmails(userId, accountId):
            address = self.senderAddress(email.sender)
            if not address:
                continue
            key = (email.account_id, address)
            groups.setdefault(key, SenderGroup(email.account_id, address)).emails.append(email)
        return list(groups.values())

    @staticmethod
    def _toDto(group: SenderGroup, accountLabel: str | None, record: Unsubscribe | None) -> SubscriptionDto:
        latest = group.latest
        name = parseaddr(latest.sender or "")[0] or None
        return SubscriptionDto(
            account_id=group.accountId,
            account_label=accountLabel,
            sender_address=group.address,
            sender_name=name,
            email_count=len(group.emails),
            last_subject=latest.subject,
            last_sent_at=latest.sent_at,
            option=group.option(),
            unsubscribed_at=record.created_at if record else None,
        )

    @staticmethod
    def senderAddress(sender: str | None) -> str:
        return parseaddr(sender or "")[1].strip().lower()
