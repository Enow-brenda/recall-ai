import uuid
from datetime import datetime

from pydantic import BaseModel

from app.modules.accounts.models.connected_account import ConnectedAccount
from app.modules.accounts.models.provider import AuthType, Provider


class ProviderInfoDto(BaseModel):
    """Public view of a provider (no internals)."""

    key: str
    display_name: str
    auth_type: AuthType
    is_active: bool

    @classmethod
    def fromModel(cls, provider: Provider) -> "ProviderInfoDto":
        return cls(
            key=provider.key,
            display_name=provider.display_name,
            auth_type=provider.auth_type,
            is_active=provider.is_active,
        )


class AccountSummaryDto(BaseModel):
    """What the frontend sees for a connected account — never the credentials."""

    id: uuid.UUID
    provider_key: str
    provider_display_name: str
    account_identifier: str
    display_label: str
    is_active: bool
    connected_at: datetime

    @classmethod
    def fromModel(cls, account: ConnectedAccount) -> "AccountSummaryDto":
        return cls(
            id=account.id,
            provider_key=account.provider.key,
            provider_display_name=account.provider.display_name,
            account_identifier=account.account_identifier,
            display_label=account.display_label,
            is_active=account.is_active,
            connected_at=account.connected_at,
        )


class ConnectProviderDto(BaseModel):
    provider: str  # a ProviderKey value, e.g. "gmail"


class ConnectRedirectDto(BaseModel):
    redirect_url: str
