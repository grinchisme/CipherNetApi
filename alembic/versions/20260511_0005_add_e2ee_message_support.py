"""Add E2EE message storage support

Revision ID: 20260511_0005
Revises: 20260403_0004
Create Date: 2026-05-11 00:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260511_0005"
down_revision = "20260403_0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("public_key", sa.Text(), nullable=True))

    op.add_column("messages", sa.Column("ciphertext", sa.Text(), nullable=True))
    op.add_column("messages", sa.Column("encrypted_key", sa.Text(), nullable=True))
    op.add_column("messages", sa.Column("iv", sa.Text(), nullable=True))
    op.execute("UPDATE messages SET ciphertext = text WHERE text IS NOT NULL")
    op.drop_column("messages", "text")


def downgrade() -> None:
    op.add_column("messages", sa.Column("text", sa.Text(), nullable=True))
    op.execute("UPDATE messages SET text = ciphertext WHERE ciphertext IS NOT NULL")
    op.drop_column("messages", "iv")
    op.drop_column("messages", "encrypted_key")
    op.drop_column("messages", "ciphertext")

    op.drop_column("users", "public_key")
