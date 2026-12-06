import logging
import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.modules.mail.models.attachment import Attachment
from app.modules.mail.models.email import Email

logger = logging.getLogger(__name__)

LOOKUP_CHUNK_SIZE = 500  # ids per IN (...) query
INBOX_LABEL = "INBOX"


class EmailRepository:
    def __init__(self, session: Session):
        self.session = session

    def findStoredExternalIds(self, accountId: uuid.UUID, externalIds: Sequence[str]) -> set[str]:
        stored: set[str] = set()
        for start in range(0, len(externalIds), LOOKUP_CHUNK_SIZE):
            chunk = externalIds[start : start + LOOKUP_CHUNK_SIZE]
            query = select(Email.external_id).where(Email.account_id == accountId, Email.external_id.in_(chunk))
            stored.update(self.session.scalars(query))
        return stored

    def findOwned(self, emailId: uuid.UUID, userId: uuid.UUID) -> Email | None:
        query = (
            select(Email)
            .options(selectinload(Email.attachments), selectinload(Email.links))
            .where(Email.id == emailId, Email.user_id == userId)
        )
        return self.session.scalars(query).first()

    def findOwnedByAttachment(self, attachmentId: uuid.UUID, userId: uuid.UUID) -> Email | None:
        query = (
            select(Email)
            .join(Attachment, Attachment.email_id == Email.id)
            .options(selectinload(Email.attachments), selectinload(Email.links))
            .where(Attachment.id == attachmentId, Email.user_id == userId)
        )
        return self.session.scalars(query).first()

    def listForAccount(self, accountId: uuid.UUID) -> list[Email]:
        query = select(Email).where(Email.account_id == accountId).order_by(Email.external_id)
        return list(self.session.scalars(query))

    def addNew(self, emails: Sequence[Email]) -> list[Email]:
        """Save emails (with their attachments and links); skips ones stored meanwhile.
        Returns the emails that were saved."""
        saved: list[Email] = []
        for email in emails:
            try:
                with self.session.begin_nested():
                    self.session.add(email)
                saved.append(email)
            except IntegrityError:
                logger.info("Email %s already stored, skipping", email.external_id)
        return saved

    def countPersonalSenders(self, userId: uuid.UUID, limit: int) -> list[tuple[str, int]]:
        """(From header, emails) for senders that wrote directly, not through a mailing list."""
        count = func.count(Email.id)
        query = (
            select(Email.sender, count)
            .where(
                Email.user_id == userId,
                Email.sender.is_not(None),
                Email.list_unsubscribe.is_(None),
                Email.list_id.is_(None),
            )
            .group_by(Email.sender)
            .order_by(count.desc())
            .limit(limit)
        )
        return [(sender, total) for sender, total in self.session.execute(query)]

    def listInboxSince(self, userId: uuid.UUID, since: datetime, limit: int) -> list[Email]:
        """Inbox mail sent after `since`, newest first."""
        query = (
            select(Email)
            .where(Email.user_id == userId, Email.sent_at >= since, Email.label_ids.contains([INBOX_LABEL]))
            .order_by(Email.sent_at.desc())
            .limit(limit)
        )
        return list(self.session.scalars(query))
