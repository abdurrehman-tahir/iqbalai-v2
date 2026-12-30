"""Independent migration: unified student question queue (T-268).

Revision ID: independent_0027
Revises: independent_0026
Create Date: 2026-12-29

Purpose: ``independent.student_question_queue`` — mirrors school_0090.
Risk: low — additive table + enum; FK to question_bank.
Reversible: yes

Hand-reviewed from ``alembic revision --autogenerate`` (model-first; drift pruned).
"""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "independent_0027"
down_revision: str = "independent_0026"
branch_labels: tuple[()] = ()
depends_on: str | None = None

_SCHEMA = "independent"


def _create_enum_if_missing(qualified_name: str, values_sql: str) -> None:
    op.execute(
        f"""
        DO $$ BEGIN
            CREATE TYPE {qualified_name} AS ENUM ({values_sql});
        EXCEPTION
            WHEN duplicate_object THEN NULL;
        END $$;
        """
    )


def upgrade() -> None:
    _create_enum_if_missing(
        f"{_SCHEMA}.student_question_queue_reason_enum",
        "'gap', 'repeat', 'spaced', 'daily'",
    )
    reason = postgresql.ENUM(
        "gap",
        "repeat",
        "spaced",
        "daily",
        name="student_question_queue_reason_enum",
        schema=_SCHEMA,
        create_type=False,
    )

    op.create_table(
        "student_question_queue",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column("student_user_id", sa.String(length=36), nullable=False),
        sa.Column("question_id", sa.String(length=36), nullable=False),
        sa.Column("scheduled_for", sa.DateTime(timezone=True), nullable=False),
        sa.Column("priority", sa.Integer(), nullable=False),
        sa.Column("reason", reason, nullable=False),
        sa.Column("context", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(now() AT TIME ZONE 'UTC')"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(now() AT TIME ZONE 'UTC')"),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "priority BETWEEN 1 AND 4",
            name="student_question_queue_priority_check",
        ),
        sa.ForeignKeyConstraint(
            ["student_user_id"],
            [f"{_SCHEMA}.users.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["question_id"],
            [f"{_SCHEMA}.question_bank.id"],
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint(
            "student_user_id",
            "question_id",
            "reason",
            name="student_question_queue_student_question_reason_uq",
        ),
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_student_question_queue_student_user_id",
        "student_question_queue",
        ["student_user_id"],
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_student_question_queue_question_id",
        "student_question_queue",
        ["question_id"],
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_student_question_queue_student_scheduled_priority",
        "student_question_queue",
        ["student_user_id", "scheduled_for", "priority"],
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_student_question_queue_deleted_at",
        "student_question_queue",
        ["deleted_at"],
        schema=_SCHEMA,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_student_question_queue_deleted_at",
        table_name="student_question_queue",
        schema=_SCHEMA,
    )
    op.drop_index(
        "ix_student_question_queue_student_scheduled_priority",
        table_name="student_question_queue",
        schema=_SCHEMA,
    )
    op.drop_index(
        "ix_student_question_queue_question_id",
        table_name="student_question_queue",
        schema=_SCHEMA,
    )
    op.drop_index(
        "ix_student_question_queue_student_user_id",
        table_name="student_question_queue",
        schema=_SCHEMA,
    )
    op.drop_table("student_question_queue", schema=_SCHEMA)
    op.execute(f"DROP TYPE IF EXISTS {_SCHEMA}.student_question_queue_reason_enum")
