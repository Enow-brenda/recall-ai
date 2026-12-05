import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.mail.models.email import Email
from app.modules.mail.models.unsubscribe import Unsubscribe


class UnsubscribeRepository:
    def __init__(self, session: Session):
        self.session = session

    def listForUser(self, userId: uuid.UUID) -> list[Unsubscribe]:
        return list(self.session.scalars(select(Unsubscribe).where(Unsubscribe.user_id == userId)))

    def find(self, accountId: uuid.UUID, senderAddress: str) -> Unsubscribe | None:
        query = select(Unsubscribe).where(Unsubscribe.account_id == accountId, Unsubscribe.sender_address == senderAddress)
        return self.session.scalars(query).first()

    def add(self, unsubscribe: Unsubscribe) -> Unsubscribe:
        self.session.add(unsubscribe)
        return unsubscribe

    def listMailingListEmails(self, userId: uuid.UUID, accountId: uuid.UUID | None = None) -> list[Email]:
        """The user's emails that carry a List-Unsubscribe header, newest first."""
        query = select(Email).where(Email.user_id == userId, Email.list_unsubscribe.is_not(None))
        if accountId is not None:
            query = query.where(Email.account_id == accountId)
        return list(self.session.scalars(query.order_by(Email.sent_at.desc())))
