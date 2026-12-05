"""chat: edited messages and uploaded images/files

Revision ID: 0007_chat_edit_uploads
Revises: 0006_gmail_push
Create Date: 2026-12-05 20:30:00

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0007_chat_edit_uploads"
down_revision: Union[str, Sequence[str], None] = "0006_gmail_push"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("messages", sa.Column("edited_at", sa.DateTime(timezone=True), nullable=True))
    op.create_table(
        "chat_uploads",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("message_id", sa.Uuid(), nullable=True),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("mime_type", sa.String(length=127), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("data", sa.LargeBinary(), nullable=False),
        sa.Column("extracted_text", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["message_id"], ["messages.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_chat_uploads_user_id"), "chat_uploads", ["user_id"], unique=False)
    op.create_index(op.f("ix_chat_uploads_message_id"), "chat_uploads", ["message_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_chat_uploads_message_id"), table_name="chat_uploads")
    op.drop_index(op.f("ix_chat_uploads_user_id"), table_name="chat_uploads")
    op.drop_table("chat_uploads")
    op.drop_column("messages", "edited_at")
