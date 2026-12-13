"""add project applications and markdown documents

Revision ID: f6b8c0d2e4a1
Revises: e4a7b9c1d2f3
Create Date: 2026-12-14 11:00:00.000000
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "f6b8c0d2e4a1"
down_revision: Union[str, None] = "e4a7b9c1d2f3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

project_status = sa.Enum(
    "DRAFT",
    "PENDING",
    "APPROVED",
    "REJECTED",
    "ARCHIVED",
    name="projectstatus",
)


def upgrade() -> None:
    op.create_table(
        "projects",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("project_type", sa.String(length=40), nullable=False),
        sa.Column("summary", sa.String(length=500), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column(
            "estimated_budget",
            sa.Numeric(precision=12, scale=2),
            nullable=False,
        ),
        sa.Column(
            "actual_budget",
            sa.Numeric(precision=12, scale=2),
            nullable=True,
        ),
        sa.Column("status", project_status, nullable=False),
        sa.Column("review_note", sa.String(length=1000), nullable=True),
        sa.Column("reviewer_id", sa.Integer(), nullable=True),
        sa.Column("submitted_at", sa.DateTime(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["users.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["reviewer_id"], ["users.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    for column in (
        "owner_id",
        "title",
        "project_type",
        "start_date",
        "end_date",
        "status",
        "reviewer_id",
        "created_at",
        "updated_at",
    ):
        op.create_index(f"ix_projects_{column}", "projects", [column])

    op.create_table(
        "project_members",
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("role", sa.String(length=60), nullable=False),
        sa.Column("joined_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["project_id"], ["projects.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("project_id", "user_id"),
    )
    op.create_table(
        "project_progress",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("author_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("progress_percent", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["author_id"], ["users.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["project_id"], ["projects.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_project_progress_project_id",
        "project_progress",
        ["project_id"],
    )
    op.create_index(
        "ix_project_progress_author_id",
        "project_progress",
        ["author_id"],
    )
    op.create_index(
        "ix_project_progress_created_at",
        "project_progress",
        ["created_at"],
    )
    op.create_table(
        "project_approval_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("action", sa.String(length=40), nullable=False),
        sa.Column("operator_id", sa.Integer(), nullable=False),
        sa.Column("note", sa.String(length=1000), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["operator_id"], ["users.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["project_id"], ["projects.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_project_approval_events_project_id",
        "project_approval_events",
        ["project_id"],
    )
    op.create_index(
        "ix_project_approval_events_action",
        "project_approval_events",
        ["action"],
    )
    op.create_index(
        "ix_project_approval_events_operator_id",
        "project_approval_events",
        ["operator_id"],
    )
    op.create_index(
        "ix_project_approval_events_created_at",
        "project_approval_events",
        ["created_at"],
    )

    op.create_table(
        "documents",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("category", sa.String(length=40), nullable=False),
        sa.Column("source_type", sa.String(length=40), nullable=False),
        sa.Column("original_name", sa.String(length=255), nullable=True),
        sa.Column("markdown", sa.Text(), nullable=False),
        sa.Column("storage_key", sa.String(length=300), nullable=False),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("tags", sa.JSON(), nullable=False),
        sa.Column("archived", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["users.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["project_id"], ["projects.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("storage_key"),
    )
    for column in (
        "owner_id",
        "project_id",
        "title",
        "category",
        "source_type",
        "archived",
        "created_at",
        "updated_at",
    ):
        op.create_index(f"ix_documents_{column}", "documents", [column])


def downgrade() -> None:
    for column in (
        "updated_at",
        "created_at",
        "archived",
        "source_type",
        "category",
        "title",
        "project_id",
        "owner_id",
    ):
        op.drop_index(f"ix_documents_{column}", table_name="documents")
    op.drop_table("documents")

    for column in (
        "created_at",
        "operator_id",
        "action",
        "project_id",
    ):
        op.drop_index(
            f"ix_project_approval_events_{column}",
            table_name="project_approval_events",
        )
    op.drop_table("project_approval_events")
    for column in ("created_at", "author_id", "project_id"):
        op.drop_index(
            f"ix_project_progress_{column}",
            table_name="project_progress",
        )
    op.drop_table("project_progress")
    op.drop_table("project_members")

    for column in (
        "updated_at",
        "created_at",
        "reviewer_id",
        "status",
        "end_date",
        "start_date",
        "project_type",
        "title",
        "owner_id",
    ):
        op.drop_index(f"ix_projects_{column}", table_name="projects")
    op.drop_table("projects")
    project_status.drop(op.get_bind(), checkfirst=True)
