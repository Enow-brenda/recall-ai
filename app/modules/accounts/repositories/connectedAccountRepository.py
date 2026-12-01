import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.modules.accounts.models.connectedAccount import ConnectedAccount
from app.modules.accounts.models.provider import Provider


class ConnectedAccountRepository:
    def __init__(self, session: Session):
        self.session = session

    def findById(self, accountId: uuid.UUID) -> ConnectedAccount | None:
        return self.session.get(ConnectedAccount, accountId)

    def findOwned(self, accountId: uuid.UUID, userId: uuid.UUID) -> ConnectedAccount | None:
        query = (
            select(ConnectedAccount)
            .options(joinedload(ConnectedAccount.provider))
            .where(ConnectedAccount.id == accountId, ConnectedAccount.user_id == userId)
        )
        return self.session.scalars(query).first()

    def findByIdentifier(self, provider: Provider, identifier: str) -> ConnectedAccount | None:
        """The account for this inbox, whichever user it belongs to."""
        query = select(ConnectedAccount).where(
            ConnectedAccount.provider_id == provider.id,
            ConnectedAccount.account_identifier == identifier,
        )
        return self.session.scalars(query).first()

    def findForUser(self, userId: uuid.UUID, provider: Provider, identifier: str) -> ConnectedAccount | None:
        query = select(ConnectedAccount).where(
            ConnectedAccount.user_id == userId,
            ConnectedAccount.provider_id == provider.id,
            ConnectedAccount.account_identifier == identifier,
        )
        return self.session.scalars(query).first()

    def listForUser(self, userId: uuid.UUID) -> list[ConnectedAccount]:
        query = (
            select(ConnectedAccount)
            .options(joinedload(ConnectedAccount.provider))
            .where(ConnectedAccount.user_id == userId)
            .order_by(ConnectedAccount.connected_at)
        )
        return list(self.session.scalars(query))

    def listActiveForUser(self, userId: uuid.UUID) -> list[ConnectedAccount]:
        return [account for account in self.listForUser(userId) if account.is_active]

    def listAllActive(self) -> list[ConnectedAccount]:
        return list(self.session.scalars(select(ConnectedAccount).where(ConnectedAccount.is_active.is_(True))))

    def listActiveByIdentifier(self, provider: Provider, identifier: str) -> list[ConnectedAccount]:
        """Every user's active connection to this inbox (several users may share one)."""
        query = select(ConnectedAccount).where(
            ConnectedAccount.provider_id == provider.id,
            ConnectedAccount.account_identifier == identifier,
            ConnectedAccount.is_active.is_(True),
        )
        return list(self.session.scalars(query))

    def add(self, account: ConnectedAccount) -> ConnectedAccount:
        self.session.add(account)
        return account
