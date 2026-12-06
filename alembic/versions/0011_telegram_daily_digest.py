"""telegram: daily digest

Revision ID: 0011_telegram_daily_digest
Revises: 0010_telegram_people_topics
Create Date: 2026-12-06 00:00:00

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0011_telegram_daily_digest"
down_revision: Union[str, Sequence[str], None] = "0010_telegram_people_topics"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("telegram_links", sa.Column("digest_enabled", sa.Boolean(), server_default=sa.text("false"), nullable=False))
    op.add_column("telegram_links", sa.Column("digest_hour", sa.SmallInteger(), server_default=sa.text("8"), nullable=False))
    op.add_column("telegram_links", sa.Column("time_zone", sa.String(length=64), server_default="UTC", nullable=False))
    op.add_column("telegram_links", sa.Column("digest_sent_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    for column in ["digest_sent_at", "time_zone", "digest_hour", "digest_enabled"]:
        op.drop_column("telegram_links", column)
