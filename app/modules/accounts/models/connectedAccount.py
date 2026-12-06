import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import ModelBase
from app.modules.accounts.models.oauthCredentials import OAuthCredentials
from app.modules.accounts.models.provider import Provider

DEFAULT_SYNC_MONTHS = 6
SYNC_MONTHS_STEP = 6
MAX_SYNC_MONTHS = 24


class ConnectedAccount(ModelBase):
    """An inbox (or other source) a user connected to Recall."""

    __tablename__ = "connected_accounts"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    provider_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("providers.id", ondelete="RESTRICT"))
    account_identifier: Mapped[str] = mapped_column(String(50), nullable=False)  # email or phone
    display_label: Mapped[str] = mapped_column(String(50), nullable=False)
    credentials: Mapped[dict] = mapped_column(JSONB, default=dict)
    is_active: Mapped[bool] = mapped_column(default=False)
    connected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Gmail mailbox position reached by the last sync; the next one reads the history since.
    history_id: Mapped[str | None] = mapped_column(String(32))
    # When the Gmail push watch lapses unless renewed.
    watch_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # How many months back the user wants mail synced (grows in steps on request).
    sync_months: Mapped[int] = mapped_column(default=DEFAULT_SYNC_MONTHS, server_default=text(str(DEFAULT_SYNC_MONTHS)))
    # Oldest date the mailbox is synced back to; None until the first sync.
    synced_since: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    provider: Mapped[Provider] = relationship()

    __table_args__ = (UniqueConstraint("user_id", "provider_id", "account_identifier"),)

    def getCredentials(self) -> OAuthCredentials | None:
        if not self.credentials:
            return None
        return OAuthCredentials.model_validate(self.credentials)

    def setCredentials(self, credentials: OAuthCredentials) -> None:
        self.credentials = credentials.model_dump(mode="json")
