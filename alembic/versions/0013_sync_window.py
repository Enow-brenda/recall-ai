"""sync window: months of mail each inbox syncs, and the chat's offer to look further back

Revision ID: 0013_sync_window
Revises: 0012_admin_testers_push
Create Date: 2026-12-06 00:00:00

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0013_sync_window"
down_revision: Union[str, Sequence[str], None] = "0012_admin_testers_push"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("connected_accounts", sa.Column("sync_months", sa.Integer(), server_default=sa.text("6"), nullable=False))
    op.add_column("connected_accounts", sa.Column("synced_since", sa.DateTime(timezone=True), nullable=True))
    op.add_column("messages", sa.Column("sync_offer_months", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("messages", "sync_offer_months")
    op.drop_column("connected_accounts", "synced_since")
    op.drop_column("connected_accounts", "sync_months")
