"""Switch authentication to username and display name

Revision ID: 20260402_0002
Revises: 20260402_0001
Create Date: 2026-04-02 00:10:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260402_0002"
down_revision = "20260402_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("users")}
    indexes = {index["name"] for index in inspector.get_indexes("users")}

    if "display_name" not in columns:
        op.add_column("users", sa.Column("display_name", sa.String(length=100), nullable=True))
        op.execute("UPDATE users SET display_name = username WHERE display_name IS NULL")
        op.alter_column("users", "display_name", existing_type=sa.String(length=100), nullable=False)

    op.alter_column(
        "users",
        "username",
        existing_type=sa.String(length=50),
        type_=sa.String(length=32),
        existing_nullable=False,
    )

    if "ix_users_email" in indexes:
        op.drop_index(op.f("ix_users_email"), table_name="users")

    if "email" in columns:
        op.drop_column("users", "email")


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("users")}
    indexes = {index["name"] for index in inspector.get_indexes("users")}

    if "email" not in columns:
        op.add_column("users", sa.Column("email", sa.String(length=255), nullable=True))
        op.execute("UPDATE users SET email = username || '@local.ciphernet' WHERE email IS NULL")
        op.alter_column("users", "email", existing_type=sa.String(length=255), nullable=False)

    if "ix_users_email" not in indexes:
        op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)

    op.alter_column(
        "users",
        "username",
        existing_type=sa.String(length=32),
        type_=sa.String(length=50),
        existing_nullable=False,
    )

    if "display_name" in columns:
        op.drop_column("users", "display_name")
