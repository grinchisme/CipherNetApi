"""Add group chat foundation

Revision ID: 20260511_0006
Revises: 20260511_0005
Create Date: 2026-05-11 00:30:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260511_0006"
down_revision = "20260511_0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("chats", sa.Column("title", sa.String(length=255), nullable=True))
    op.add_column("chats", sa.Column("is_group", sa.Boolean(), nullable=False, server_default=sa.text("false")))
    op.add_column("chats", sa.Column("created_by", sa.Integer(), nullable=True))
    op.add_column("chats", sa.Column("avatar_url", sa.Text(), nullable=True))
    op.create_foreign_key(
        op.f("fk_chats_created_by_users"),
        "chats",
        "users",
        ["created_by"],
        ["id"],
        ondelete="SET NULL",
    )

    op.add_column("chat_participants", sa.Column("id", sa.Integer(), nullable=True))
    op.execute("CREATE SEQUENCE chat_participants_id_seq OWNED BY chat_participants.id")
    op.execute("ALTER TABLE chat_participants ALTER COLUMN id SET DEFAULT nextval('chat_participants_id_seq')")
    op.execute("UPDATE chat_participants SET id = nextval('chat_participants_id_seq') WHERE id IS NULL")
    op.alter_column("chat_participants", "id", nullable=False)

    op.add_column(
        "chat_participants",
        sa.Column("role", sa.String(length=20), nullable=False, server_default="member"),
    )
    op.add_column(
        "chat_participants",
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )

    op.drop_constraint(op.f("pk_chat_participants"), "chat_participants", type_="primary")
    op.create_primary_key(op.f("pk_chat_participants"), "chat_participants", ["id"])
    op.create_unique_constraint(
        op.f("uq_chat_participants_chat_id_user_id"),
        "chat_participants",
        ["chat_id", "user_id"],
    )
    op.create_index(op.f("ix_chat_participants_chat_id"), "chat_participants", ["chat_id"], unique=False)
    op.create_index(op.f("ix_chat_participants_user_id"), "chat_participants", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_chat_participants_user_id"), table_name="chat_participants")
    op.drop_index(op.f("ix_chat_participants_chat_id"), table_name="chat_participants")
    op.drop_constraint(op.f("uq_chat_participants_chat_id_user_id"), "chat_participants", type_="unique")
    op.drop_constraint(op.f("pk_chat_participants"), "chat_participants", type_="primary")
    op.create_primary_key(op.f("pk_chat_participants"), "chat_participants", ["user_id", "chat_id"])

    op.drop_column("chat_participants", "joined_at")
    op.drop_column("chat_participants", "role")
    op.execute("ALTER TABLE chat_participants ALTER COLUMN id DROP DEFAULT")
    op.drop_column("chat_participants", "id")
    op.execute("DROP SEQUENCE chat_participants_id_seq")

    op.drop_constraint(op.f("fk_chats_created_by_users"), "chats", type_="foreignkey")
    op.drop_column("chats", "avatar_url")
    op.drop_column("chats", "created_by")
    op.drop_column("chats", "is_group")
    op.drop_column("chats", "title")
