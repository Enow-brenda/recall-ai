import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.modules.accounts.models.connectedAccount import ConnectedAccount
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
    sync_months: int  # how far back the user asked to sync
    synced_since: datetime | None  # how far back mail is stored; None before the first sync
    is_syncing: bool = False
    sync_error: str | None = None  # why the last sync failed, in words for the user

    @classmethod
    def fromModel(
        cls, account: ConnectedAccount, isSyncing: bool = False, syncError: str | None = None
    ) -> "AccountSummaryDto":
        return cls(
            id=account.id,
            provider_key=account.provider.key,
            provider_display_name=account.provider.display_name,
            account_identifier=account.account_identifier,
            display_label=account.display_label,
            is_active=account.is_active,
            connected_at=account.connected_at,
            sync_months=account.sync_months,
            synced_since=account.synced_since,
            is_syncing=isSyncing,
            sync_error=syncError,
        )


class ConnectProviderDto(BaseModel):
    provider: str  # a ProviderKey value, e.g. "gmail"


class ExtendSyncDto(BaseModel):
    """Sync further back: up to `months` months (capped at two years)."""

    months: int = Field(gt=0)
    account_ids: list[uuid.UUID] | None = None  # None: every active inbox


class ConnectRedirectDto(BaseModel):
    redirect_url: str
