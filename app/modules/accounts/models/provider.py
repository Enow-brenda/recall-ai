import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, String, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import ModelBase
from app.core.enum_values import enumValues


class AuthType(str, enum.Enum):
    OAUTH = "oauth"
    PHONE_VERIFICATION = "phone_verification"


class ProviderKey(str, enum.Enum):
    GMAIL = "gmail"
    WHATSAPP = "whatsapp"
    SLACK = "slack"
    SMS = "sms"


class Provider(ModelBase):
    """A service an inbox can be connected from (Gmail, WhatsApp...)."""

    __tablename__ = "providers"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))
    display_name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    key: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)  # a ProviderKey value
    auth_type: Mapped[AuthType] = mapped_column(
        Enum(AuthType, name="auth_type", create_type=True, values_callable=enumValues)
    )
    is_active: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    activated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
