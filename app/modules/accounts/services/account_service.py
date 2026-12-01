import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ProviderDisabledError
from app.modules.accounts.dto.account_dto import AccountSummaryDto, ProviderInfoDto
from app.modules.accounts.models.connected_account import ConnectedAccount
from app.modules.accounts.models.provider import Provider
from app.modules.accounts.repositories.connected_account_repository import ConnectedAccountRepository
from app.modules.accounts.repositories.provider_repository import ProviderRepository


class AccountService:
    def __init__(self, session: Session):
        self.session = session
        self.accounts = ConnectedAccountRepository(session)
        self.providers = ProviderRepository(session)

    def listAccounts(self, userId: uuid.UUID) -> list[AccountSummaryDto]:
        return [AccountSummaryDto.fromModel(account) for account in self.accounts.listForUser(userId)]

    def listProviders(self) -> list[ProviderInfoDto]:
        return [ProviderInfoDto.fromModel(provider) for provider in self.providers.listAll()]

    def requireActiveProvider(self, key: str) -> Provider:
        """A provider the user is allowed to connect right now."""
        provider = self.providers.findByKey(key)
        if provider is None:
            raise NotFoundError(f"Provider '{key}' not found")
        if not provider.is_active:
            raise ProviderDisabledError(f"{provider.display_name} is not available yet")
        return provider

    def requireOwnedAccount(self, accountId: uuid.UUID, userId: uuid.UUID) -> ConnectedAccount:
        account = self.accounts.findOwned(accountId, userId)
        if account is None:
            raise NotFoundError("Account not found")
        return account

    def toggleAccount(self, accountId: uuid.UUID, userId: uuid.UUID) -> AccountSummaryDto:
        account = self.requireOwnedAccount(accountId, userId)
        account.is_active = not account.is_active
        self.session.commit()
        return AccountSummaryDto.fromModel(account)
