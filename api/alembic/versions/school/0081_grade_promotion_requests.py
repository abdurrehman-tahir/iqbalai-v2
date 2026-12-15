"""Add grade_promotion_requests table (T-250, Flow 2 §3.4 / ARCH §6.21).

Revision ID: school_0081
Revises: school_0080
Create Date: 2026-12-15

Purpose: Coordinator-initiated promotion request store (exclusion list +
state machine). Model-first from GradePromotionRequest; enum created
idempotently (AUDIT_LOG [migration-enum-create]).
Risk: low — additive table + one enum.
Reversible: yes
"""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "school_0081"
down_revision: str = "school_0080"
branch_labels: tuple[()] = ()
depends_on: str | None = None

_SCHEMA = "school"
_STATUS_VALUES = (
    "pending_approval",
    "approved",
    "rejected",
    "executing",
    "executed",
    "expired",
    "failed",
)
_ENUM_NAME = "grade_promotion_requests_status_enum"


def _create_enum_if_missing(qualified_name: str, values_sql: str) -> None:
    op.execute(
        f"""
        DO $$ BEGIN
            CREATE TYPE {qualified_name} AS ENUM ({values_sql});
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
        """
    )


def upgrade() -> None:
    conn = op.get_bind()
    if conn.execute(
        sa.text(
            "SELECT 1 FROM information_schema.tables "
            "WHERE table_schema = :schema AND table_name = 'grade_promotion_requests'"
        ),
        {"schema": _SCHEMA},
    ).scalar():
        return

    values_sql = ", ".join(f"'{v}'" for v in _STATUS_VALUES)
    _create_enum_if_missing(f"{_SCHEMA}.{_ENUM_NAME}", values_sql)

    status_type = postgresql.ENUM(
        *_STATUS_VALUES,
        name=_ENUM_NAME,
        schema=_SCHEMA,
        create_type=False,
    )

    op.create_table(
        "grade_promotion_requests",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "school_id",
            sa.String(36),
            sa.ForeignKey(f"{_SCHEMA}.schools.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "initiating_grade_id",
            sa.String(36),
            sa.ForeignKey(f"{_SCHEMA}.grades.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "target_grade_id",
            sa.String(36),
            sa.ForeignKey(f"{_SCHEMA}.grades.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "initiated_by_user_id",
            sa.String(36),
            sa.ForeignKey(f"{_SCHEMA}.users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "approved_by_user_id",
            sa.String(36),
            sa.ForeignKey(f"{_SCHEMA}.users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "exclusion_list",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "status",
            status_type,
            nullable=False,
            server_default="pending_approval",
        ),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("failure_reason", sa.Text(), nullable=True),
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_grade_promotion_requests_school_id",
        "grade_promotion_requests",
        ["school_id"],
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_grade_promotion_requests_initiating_grade_id",
        "grade_promotion_requests",
        ["initiating_grade_id"],
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_grade_promotion_requests_target_grade_id",
        "grade_promotion_requests",
        ["target_grade_id"],
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_grade_promotion_requests_initiated_by_user_id",
        "grade_promotion_requests",
        ["initiated_by_user_id"],
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_grade_promotion_requests_approved_by_user_id",
        "grade_promotion_requests",
        ["approved_by_user_id"],
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_grade_promotion_requests_status",
        "grade_promotion_requests",
        ["status"],
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_grade_promotion_requests_deleted_at",
        "grade_promotion_requests",
        ["deleted_at"],
        schema=_SCHEMA,
    )

    # Tenant isolation (ARCH §3.7) — platform_admin bypasses school_id filter.
    op.execute(
        f"ALTER TABLE {_SCHEMA}.grade_promotion_requests ENABLE ROW LEVEL SECURITY"
    )
    op.execute(
        f"ALTER TABLE {_SCHEMA}.grade_promotion_requests FORCE ROW LEVEL SECURITY"
    )
    op.execute(
        f"""
        CREATE POLICY grade_promotion_requests_isolation
        ON {_SCHEMA}.grade_promotion_requests
        USING (
            current_setting('app.current_role', true) = 'platform_admin'
            OR school_id = current_setting('app.current_school_id', true)
        )
        """
    )


def downgrade() -> None:
    op.execute(
        f"DROP POLICY IF EXISTS grade_promotion_requests_isolation "
        f"ON {_SCHEMA}.grade_promotion_requests"
    )
    op.drop_index(
        "ix_grade_promotion_requests_deleted_at",
        table_name="grade_promotion_requests",
        schema=_SCHEMA,
    )
    op.drop_index(
        "ix_grade_promotion_requests_status",
        table_name="grade_promotion_requests",
        schema=_SCHEMA,
    )
    op.drop_index(
        "ix_grade_promotion_requests_initiated_by_user_id",
        table_name="grade_promotion_requests",
        schema=_SCHEMA,
    )
    op.drop_index(
        "ix_grade_promotion_requests_approved_by_user_id",
        table_name="grade_promotion_requests",
        schema=_SCHEMA,
    )
    op.drop_index(
        "ix_grade_promotion_requests_target_grade_id",
        table_name="grade_promotion_requests",
        schema=_SCHEMA,
    )
    op.drop_index(
        "ix_grade_promotion_requests_initiating_grade_id",
        table_name="grade_promotion_requests",
        schema=_SCHEMA,
    )
    op.drop_index(
        "ix_grade_promotion_requests_school_id",
        table_name="grade_promotion_requests",
        schema=_SCHEMA,
    )
    op.drop_table("grade_promotion_requests", schema=_SCHEMA)
    op.execute(f"DROP TYPE IF EXISTS {_SCHEMA}.{_ENUM_NAME}")
