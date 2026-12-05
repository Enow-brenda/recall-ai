"""telegram: the mail categories each user wants alerts for

Revision ID: 0009_telegram_alert_categories
Revises: 0008_telegram_unsubscribe
Create Date: 2026-12-05 23:30:00

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0009_telegram_alert_categories"
down_revision: Union[str, Sequence[str], None] = "0008_telegram_unsubscribe"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "telegram_links",
        sa.Column(
            "alert_categories",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[\"important\"]'::jsonb"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("telegram_links", "alert_categories")
