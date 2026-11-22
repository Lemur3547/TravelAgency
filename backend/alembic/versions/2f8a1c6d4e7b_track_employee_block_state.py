"""Rename employee activation state and add block state

Revision ID: 2f8a1c6d4e7b
Revises: 20261120_01
Create Date: 2026-11-22
"""

from alembic import op
import sqlalchemy as sa


revision = "2f8a1c6d4e7b"
down_revision = "20261120_01"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    columns = {column["name"] for column in sa.inspect(bind).get_columns("employees")}

    if "is_active" in columns and "is_activated" not in columns:
        op.alter_column(
            "employees",
            "is_active",
            new_column_name="is_activated",
            existing_type=sa.Boolean(),
            existing_nullable=False,
        )

    columns = {column["name"] for column in sa.inspect(bind).get_columns("employees")}
    if "is_blocked" not in columns:
        op.add_column(
            "employees",
            sa.Column("is_blocked", sa.Boolean(), nullable=False, server_default=sa.false()),
        )
        op.alter_column("employees", "is_blocked", server_default=None)

        bind.execute(
            sa.text(
                "UPDATE employees "
                "SET is_blocked = TRUE "
                "WHERE is_activated = FALSE AND invite_token IS NULL"
            )
        )


def downgrade() -> None:
    bind = op.get_bind()
    columns = {column["name"] for column in sa.inspect(bind).get_columns("employees")}

    if "is_activated" in columns and "is_active" not in columns:
        op.alter_column(
            "employees",
            "is_activated",
            new_column_name="is_active",
            existing_type=sa.Boolean(),
            existing_nullable=False,
        )
    if "is_blocked" in columns:
        op.drop_column("employees", "is_blocked")
