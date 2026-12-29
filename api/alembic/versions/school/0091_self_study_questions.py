"""School migration: persist self-study questions (T-269).

Revision ID: school_0091
Revises: school_0090
Create Date: 2026-12-30

Purpose: ``school.self_study_questions`` — Flow 8 asks tagged to session +
material/topic so Flow 9 can collect ``mode=reference_self_study``.
Risk: low — additive table + enum.
Reversible: yes

Hand-reviewed from ``alembic revision --autogenerate`` (model-first; drift pruned).
"""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "school_0091"
down_revision: str = "school_0090"
branch_labels: tuple[()] = ()
depends_on: str | None = None

_SCHEMA = "school"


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
        f"{_SCHEMA}.self_study_questions_mode_enum",
        "'reference_self_study'",
    )
    tenant = postgresql.ENUM(
        "school",
        "independent",
        name="self_study_tenant_type_enum",
        schema=_SCHEMA,
        create_type=False,
    )
    mode = postgresql.ENUM(
        "reference_self_study",
        name="self_study_questions_mode_enum",
        schema=_SCHEMA,
        create_type=False,
    )
    op.create_table(
        "self_study_questions",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column("tenant_type", tenant, nullable=False),
        sa.Column("student_user_id", sa.String(length=36), nullable=False),
        sa.Column("session_id", sa.String(length=36), nullable=False),
        sa.Column("material_id", sa.String(length=36), nullable=True),
        sa.Column("topic_id", sa.String(length=64), nullable=True),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("mode", mode, nullable=False),
        sa.Column("content_element_ref", sa.String(length=255), nullable=False),
        sa.Column("asked_at", sa.DateTime(timezone=True), nullable=False),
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
        sa.ForeignKeyConstraint(
            ["student_user_id"],
            [f"{_SCHEMA}.users.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            [f"{_SCHEMA}.self_study_sessions.id"],
            ondelete="CASCADE",
        ),
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_self_study_questions_student_user_id",
        "self_study_questions",
        ["student_user_id"],
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_self_study_questions_session_id",
        "self_study_questions",
        ["session_id"],
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_self_study_questions_material_id",
        "self_study_questions",
        ["material_id"],
        schema=_SCHEMA,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_self_study_questions_material_id",
        table_name="self_study_questions",
        schema=_SCHEMA,
    )
    op.drop_index(
        "ix_self_study_questions_session_id",
        table_name="self_study_questions",
        schema=_SCHEMA,
    )
    op.drop_index(
        "ix_self_study_questions_student_user_id",
        table_name="self_study_questions",
        schema=_SCHEMA,
    )
    op.drop_table("self_study_questions", schema=_SCHEMA)
    op.execute(f"DROP TYPE IF EXISTS {_SCHEMA}.self_study_questions_mode_enum")
