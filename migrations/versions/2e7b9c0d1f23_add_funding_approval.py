"""add funding approval workflow

Revision ID: 2e7b9c0d1f23
Revises: f1a2b3c4d5e6
Create Date: 2026-12-01 19:20:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "2e7b9c0d1f23"
down_revision: Union[str, None] = "f1a2b3c4d5e6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

funding_status = sa.Enum(
    "PENDING",
    "APPROVED",
    "REJECTED",
    name="fundingstatus",
)


def upgrade() -> None:
    op.create_table(
        "funding_requests",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("applicant_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=120), nullable=False),
        sa.Column("category", sa.String(length=30), nullable=False),
        sa.Column("amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("purpose", sa.Text(), nullable=False),
        sa.Column("budget_details", sa.Text(), nullable=True),
        sa.Column("expected_date", sa.Date(), nullable=True),
        sa.Column("status", funding_status, nullable=False),
        sa.Column("review_note", sa.String(length=500), nullable=True),
        sa.Column("reviewed_by", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(
            ["applicant_id"], ["users.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["reviewed_by"], ["users.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_funding_requests_applicant_id"),
        "funding_requests",
        ["applicant_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_funding_requests_title"),
        "funding_requests",
        ["title"],
        unique=False,
    )
    op.create_index(
        op.f("ix_funding_requests_category"),
        "funding_requests",
        ["category"],
        unique=False,
    )
    op.create_index(
        op.f("ix_funding_requests_status"),
        "funding_requests",
        ["status"],
        unique=False,
    )
    op.create_index(
        op.f("ix_funding_requests_reviewed_by"),
        "funding_requests",
        ["reviewed_by"],
        unique=False,
    )
    op.create_index(
        op.f("ix_funding_requests_created_at"),
        "funding_requests",
        ["created_at"],
        unique=False,
    )

    op.create_table(
        "funding_approval_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("request_id", sa.Integer(), nullable=False),
        sa.Column("action", sa.String(length=30), nullable=False),
        sa.Column("operator_id", sa.Integer(), nullable=False),
        sa.Column("note", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["operator_id"], ["users.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["request_id"], ["funding_requests.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_funding_approval_events_request_id"),
        "funding_approval_events",
        ["request_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_funding_approval_events_action"),
        "funding_approval_events",
        ["action"],
        unique=False,
    )
    op.create_index(
        op.f("ix_funding_approval_events_operator_id"),
        "funding_approval_events",
        ["operator_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_funding_approval_events_created_at"),
        "funding_approval_events",
        ["created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_funding_approval_events_created_at"),
        table_name="funding_approval_events",
    )
    op.drop_index(
        op.f("ix_funding_approval_events_operator_id"),
        table_name="funding_approval_events",
    )
    op.drop_index(
        op.f("ix_funding_approval_events_action"),
        table_name="funding_approval_events",
    )
    op.drop_index(
        op.f("ix_funding_approval_events_request_id"),
        table_name="funding_approval_events",
    )
    op.drop_table("funding_approval_events")

    op.drop_index(
        op.f("ix_funding_requests_created_at"),
        table_name="funding_requests",
    )
    op.drop_index(
        op.f("ix_funding_requests_reviewed_by"),
        table_name="funding_requests",
    )
    op.drop_index(
        op.f("ix_funding_requests_status"),
        table_name="funding_requests",
    )
    op.drop_index(
        op.f("ix_funding_requests_category"),
        table_name="funding_requests",
    )
    op.drop_index(
        op.f("ix_funding_requests_title"),
        table_name="funding_requests",
    )
    op.drop_index(
        op.f("ix_funding_requests_applicant_id"),
        table_name="funding_requests",
    )
    op.drop_table("funding_requests")
    funding_status.drop(op.get_bind(), checkfirst=True)
