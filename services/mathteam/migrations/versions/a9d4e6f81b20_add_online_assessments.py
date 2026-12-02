"""add teacher role and online assessments

Revision ID: a9d4e6f81b20
Revises: 2e7b9c0d1f23
Create Date: 2026-12-03 09:00:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "a9d4e6f81b20"
down_revision: Union[str, None] = "2e7b9c0d1f23"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TYPE userrole ADD VALUE IF NOT EXISTS 'TEACHER'")

    comparison_enum = sa.Enum("DRAFT", "PUBLISHED", "CLOSED", name="assessmentstatus")
    file_kind_enum = sa.Enum("PAPER", "BUNDLE", name="assessmentfilekind")

    op.create_table(
        "assessments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "created_by",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("instructions", sa.Text(), nullable=True),
        sa.Column("start_at", sa.DateTime(), nullable=False),
        sa.Column("end_at", sa.DateTime(), nullable=False),
        sa.Column("max_score", sa.Integer(), nullable=False),
        sa.Column("status", comparison_enum, nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("published_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_assessments_created_by", "assessments", ["created_by"])
    op.create_index("ix_assessments_title", "assessments", ["title"])
    op.create_index("ix_assessments_start_at", "assessments", ["start_at"])
    op.create_index("ix_assessments_end_at", "assessments", ["end_at"])
    op.create_index("ix_assessments_status", "assessments", ["status"])

    op.create_table(
        "assessment_files",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "assessment_id",
            sa.Integer(),
            sa.ForeignKey("assessments.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "uploaded_by",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("kind", file_kind_enum, nullable=False),
        sa.Column("original_name", sa.String(255), nullable=False),
        sa.Column("storage_key", sa.String(255), nullable=False, unique=True),
        sa.Column("mime_type", sa.String(120), nullable=False),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index(
        "ix_assessment_files_assessment_id",
        "assessment_files",
        ["assessment_id"],
    )
    op.create_index(
        "ix_assessment_files_uploaded_by",
        "assessment_files",
        ["uploaded_by"],
    )
    op.create_index("ix_assessment_files_kind", "assessment_files", ["kind"])

    op.create_table(
        "assessment_submissions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "assessment_id",
            sa.Integer(),
            sa.ForeignKey("assessments.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("latest_version", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint(
            "assessment_id",
            "user_id",
            name="uq_assessment_submission_user",
        ),
    )
    op.create_index(
        "ix_assessment_submissions_assessment_id",
        "assessment_submissions",
        ["assessment_id"],
    )
    op.create_index(
        "ix_assessment_submissions_user_id",
        "assessment_submissions",
        ["user_id"],
    )

    op.create_table(
        "assessment_submission_versions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "submission_id",
            sa.Integer(),
            sa.ForeignKey("assessment_submissions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("version_no", sa.Integer(), nullable=False),
        sa.Column("submitted_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint(
            "submission_id",
            "version_no",
            name="uq_submission_version_no",
        ),
    )
    op.create_index(
        "ix_assessment_submission_versions_submission_id",
        "assessment_submission_versions",
        ["submission_id"],
    )
    op.create_index(
        "ix_assessment_submission_versions_submitted_at",
        "assessment_submission_versions",
        ["submitted_at"],
    )

    op.create_table(
        "assessment_submission_files",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "version_id",
            sa.Integer(),
            sa.ForeignKey(
                "assessment_submission_versions.id", ondelete="CASCADE"
            ),
            nullable=False,
        ),
        sa.Column("original_name", sa.String(255), nullable=False),
        sa.Column("storage_key", sa.String(255), nullable=False, unique=True),
        sa.Column("mime_type", sa.String(120), nullable=False),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index(
        "ix_assessment_submission_files_version_id",
        "assessment_submission_files",
        ["version_id"],
    )

    op.create_table(
        "assessment_grades",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "assessment_id",
            sa.Integer(),
            sa.ForeignKey("assessments.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "submission_version_id",
            sa.Integer(),
            sa.ForeignKey(
                "assessment_submission_versions.id", ondelete="CASCADE"
            ),
            nullable=False,
        ),
        sa.Column(
            "grader_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("score", sa.Numeric(7, 2), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("graded_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint(
            "assessment_id",
            "user_id",
            name="uq_assessment_grade_user",
        ),
        sa.UniqueConstraint(
            "submission_version_id",
            name="uq_assessment_grade_version",
        ),
    )
    op.create_index(
        "ix_assessment_grades_assessment_id",
        "assessment_grades",
        ["assessment_id"],
    )
    op.create_index(
        "ix_assessment_grades_user_id",
        "assessment_grades",
        ["user_id"],
    )
    op.create_index(
        "ix_assessment_grades_submission_version_id",
        "assessment_grades",
        ["submission_version_id"],
    )
    op.create_index(
        "ix_assessment_grades_grader_id",
        "assessment_grades",
        ["grader_id"],
    )
    op.create_index(
        "ix_assessment_grades_graded_at",
        "assessment_grades",
        ["graded_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_assessment_grades_graded_at", table_name="assessment_grades")
    op.drop_index("ix_assessment_grades_grader_id", table_name="assessment_grades")
    op.drop_index(
        "ix_assessment_grades_submission_version_id",
        table_name="assessment_grades",
    )
    op.drop_index("ix_assessment_grades_user_id", table_name="assessment_grades")
    op.drop_index(
        "ix_assessment_grades_assessment_id", table_name="assessment_grades"
    )
    op.drop_table("assessment_grades")
    op.drop_index(
        "ix_assessment_submission_files_version_id",
        table_name="assessment_submission_files",
    )
    op.drop_table("assessment_submission_files")
    op.drop_index(
        "ix_assessment_submission_versions_submitted_at",
        table_name="assessment_submission_versions",
    )
    op.drop_index(
        "ix_assessment_submission_versions_submission_id",
        table_name="assessment_submission_versions",
    )
    op.drop_table("assessment_submission_versions")
    op.drop_index(
        "ix_assessment_submissions_user_id",
        table_name="assessment_submissions",
    )
    op.drop_index(
        "ix_assessment_submissions_assessment_id",
        table_name="assessment_submissions",
    )
    op.drop_table("assessment_submissions")
    op.drop_index("ix_assessment_files_kind", table_name="assessment_files")
    op.drop_index(
        "ix_assessment_files_uploaded_by", table_name="assessment_files"
    )
    op.drop_index(
        "ix_assessment_files_assessment_id", table_name="assessment_files"
    )
    op.drop_table("assessment_files")
    op.drop_index("ix_assessments_status", table_name="assessments")
    op.drop_index("ix_assessments_end_at", table_name="assessments")
    op.drop_index("ix_assessments_start_at", table_name="assessments")
    op.drop_index("ix_assessments_title", table_name="assessments")
    op.drop_index("ix_assessments_created_by", table_name="assessments")
    op.drop_table("assessments")

    if op.get_bind().dialect.name == "postgresql":
        op.execute("ALTER TYPE assessmentfilekind RENAME TO assessmentfilekind_old")
        op.execute("ALTER TYPE assessmentstatus RENAME TO assessmentstatus_old")
        op.execute("DROP TYPE assessmentfilekind_old")
        op.execute("DROP TYPE assessmentstatus_old")
        op.execute("UPDATE users SET role = 'STUDENT' WHERE role::text = 'TEACHER'")
        op.execute("ALTER TYPE userrole RENAME TO userrole_legacy")
        op.execute("CREATE TYPE userrole AS ENUM ('STUDENT', 'LEADER')")
        op.execute("ALTER TABLE users ALTER COLUMN role DROP DEFAULT")
        op.execute(
            "ALTER TABLE users ALTER COLUMN role TYPE userrole "
            "USING role::text::userrole"
        )
        op.execute("DROP TYPE userrole_legacy")
    else:
        op.execute("UPDATE users SET role = 'STUDENT' WHERE role = 'TEACHER'")
