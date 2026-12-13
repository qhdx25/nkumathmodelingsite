"""add database-driven identities and permissions

Revision ID: e4a7b9c1d2f3
Revises: a9d4e6f81b20
Create Date: 2026-12-14 10:00:00.000000
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "e4a7b9c1d2f3"
down_revision: Union[str, None] = "a9d4e6f81b20"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "identity_definitions",
        sa.Column("key", sa.String(length=40), nullable=False),
        sa.Column("name", sa.String(length=60), nullable=False),
        sa.Column("description", sa.String(length=200), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("is_builtin", sa.Boolean(), nullable=False),
        sa.Column("permissions_initialized", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("key"),
        sa.UniqueConstraint("name"),
    )
    op.create_table(
        "permission_definitions",
        sa.Column("key", sa.String(length=80), nullable=False),
        sa.Column("module", sa.String(length=40), nullable=False),
        sa.Column("action", sa.String(length=30), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("description", sa.String(length=240), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("key"),
    )
    op.create_index(
        "ix_permission_definitions_module",
        "permission_definitions",
        ["module"],
    )
    op.create_index(
        "ix_permission_definitions_action",
        "permission_definitions",
        ["action"],
    )
    op.create_table(
        "identity_permissions",
        sa.Column("identity_key", sa.String(length=40), nullable=False),
        sa.Column("permission_key", sa.String(length=80), nullable=False),
        sa.Column("granted_by", sa.Integer(), nullable=True),
        sa.Column("granted_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["granted_by"], ["users.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["identity_key"],
            ["identity_definitions.key"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["permission_key"],
            ["permission_definitions.key"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("identity_key", "permission_key"),
    )
    op.create_table(
        "user_identities",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("identity_key", sa.String(length=40), nullable=False),
        sa.Column("assigned_by", sa.Integer(), nullable=True),
        sa.Column("assigned_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["assigned_by"], ["users.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["identity_key"],
            ["identity_definitions.key"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("user_id", "identity_key"),
    )
    op.create_table(
        "access_audit_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("operator_id", sa.Integer(), nullable=True),
        sa.Column("action", sa.String(length=60), nullable=False),
        sa.Column("target", sa.String(length=160), nullable=False),
        sa.Column("detail", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["operator_id"], ["users.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_access_audit_logs_operator_id",
        "access_audit_logs",
        ["operator_id"],
    )
    op.create_index(
        "ix_access_audit_logs_action",
        "access_audit_logs",
        ["action"],
    )
    op.create_index(
        "ix_access_audit_logs_created_at",
        "access_audit_logs",
        ["created_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_access_audit_logs_created_at", table_name="access_audit_logs"
    )
    op.drop_index(
        "ix_access_audit_logs_action", table_name="access_audit_logs"
    )
    op.drop_index(
        "ix_access_audit_logs_operator_id", table_name="access_audit_logs"
    )
    op.drop_table("access_audit_logs")
    op.drop_table("user_identities")
    op.drop_table("identity_permissions")
    op.drop_index(
        "ix_permission_definitions_action",
        table_name="permission_definitions",
    )
    op.drop_index(
        "ix_permission_definitions_module",
        table_name="permission_definitions",
    )
    op.drop_table("permission_definitions")
    op.drop_table("identity_definitions")
