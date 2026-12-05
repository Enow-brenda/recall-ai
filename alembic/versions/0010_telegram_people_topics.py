"""telegram: important people and topics for alerts

Revision ID: 0010_telegram_people_topics
Revises: 0009_telegram_alert_categories
Create Date: 2026-12-06 00:00:00

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0010_telegram_people_topics"
down_revision: Union[str, Sequence[str], None] = "0009_telegram_alert_categories"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

COLUMNS = ["important_senders", "important_topics"]


def upgrade() -> None:
    for column in COLUMNS:
        op.add_column(
            "telegram_links",
            sa.Column(column, postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
        )


def downgrade() -> None:
    for column in COLUMNS:
        op.drop_column("telegram_links", column)
