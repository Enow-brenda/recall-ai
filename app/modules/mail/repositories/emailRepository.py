import logging
import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.modules.mail.models.attachment import Attachment
from app.modules.mail.models.email import Email

logger = logging.getLogger(__name__)

LOOKUP_CHUNK_SIZE = 500  # ids per IN (...) query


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
