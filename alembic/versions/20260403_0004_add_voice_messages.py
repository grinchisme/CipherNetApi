"""Add voice messages

Revision ID: 20260403_0004
Revises: 20260403_0003
Create Date: 2026-04-03 00:10:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260403_0004"
down_revision = "20260403_0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("messages", sa.Column("type", sa.Text(), nullable=False, server_default="text"))
    op.add_column("messages", sa.Column("audio_url", sa.Text(), nullable=True))
    op.alter_column("messages", "text", existing_type=sa.Text(), nullable=True)


def downgrade() -> None:
    op.alter_column("messages", "text", existing_type=sa.Text(), nullable=False)
    op.drop_column("messages", "audio_url")
    op.drop_column("messages", "type")
