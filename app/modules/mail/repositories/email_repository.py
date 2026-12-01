import logging
import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.mail.models.email import Email

logger = logging.getLogger(__name__)


class EmailRepository:
    def __init__(self, session: Session):
        self.session = session

    def findStoredExternalIds(self, accountId: uuid.UUID, externalIds: Sequence[str]) -> set[str]:
        if not externalIds:
            return set()
        query = select(Email.external_id).where(Email.account_id == accountId, Email.external_id.in_(externalIds))
        return set(self.session.scalars(query))

    def addAll(self, emails: Sequence[Email]) -> int:
        """Save emails (with their attachments and links); skips ones stored meanwhile."""
        saved = 0
        for email in emails:
            try:
                with self.session.begin_nested():
                    self.session.add(email)
                saved += 1
            except IntegrityError:
                logger.info("Email %s already stored, skipping", email.external_id)
        return saved
