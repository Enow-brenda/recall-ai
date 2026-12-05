"""telegram links and mailing-list unsubscribes

Revision ID: 0008_telegram_unsubscribe
Revises: 0007_chat_edit_uploads
Create Date: 2026-12-05 22:30:00

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0008_telegram_unsubscribe"
down_revision: Union[str, Sequence[str], None] = "0007_chat_edit_uploads"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

UNSUBSCRIBE_METHOD = postgresql.ENUM("one_click", "link", "mailto", name="unsubscribe_method", create_type=False)


def upgrade() -> None:
    op.create_table(
        "telegram_links",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("chat_id", sa.BigInteger(), nullable=True),
        sa.Column("telegram_username", sa.String(length=64), nullable=True),
        sa.Column("linked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("link_token_hash", sa.String(length=64), nullable=True),
        sa.Column("link_token_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("alerts_enabled", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("conversation_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["conversation_id"], ["conversations.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id"),
        sa.UniqueConstraint("chat_id"),
        sa.UniqueConstraint("link_token_hash"),
    )

    UNSUBSCRIBE_METHOD.create(op.get_bind(), checkfirst=True)
    op.create_table(
        "unsubscribes",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("account_id", sa.Uuid(), nullable=False),
        sa.Column("sender_address", sa.String(length=255), nullable=False),
        sa.Column("method", UNSUBSCRIBE_METHOD, nullable=False),
        sa.Column("target", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["account_id"], ["connected_accounts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("account_id", "sender_address"),
    )
    op.create_index(op.f("ix_unsubscribes_user_id"), "unsubscribes", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_unsubscribes_user_id"), table_name="unsubscribes")
    op.drop_table("unsubscribes")
    UNSUBSCRIBE_METHOD.drop(op.get_bind(), checkfirst=True)
    op.drop_table("telegram_links")
