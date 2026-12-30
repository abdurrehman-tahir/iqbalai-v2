"""School migration: intelligence collection store (T-268).

Revision ID: school_0088
Revises: school_0087
Create Date: 2026-12-29

Purpose: ``school.collected_questions`` — Flow 9 collection store. Does not
alter M-12 ``school.student_questions``.
Risk: low — additive table + enums.
Reversible: yes

Hand-reviewed from ``alembic revision --autogenerate`` (model-first; drift pruned).
"""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "school_0088"
down_revision: str = "school_0087"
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


def _enum(name: str, *values: str) -> postgresql.ENUM:
    return postgresql.ENUM(*values, name=name, schema=_SCHEMA, create_type=False)


def upgrade() -> None:
    _create_enum_if_missing(
        f"{_SCHEMA}.collected_questions_tenant_type_enum",
        "'school', 'independent'",
    )
    _create_enum_if_missing(
        f"{_SCHEMA}.collected_questions_mode_enum",
        "'lecture', 'reference_self_study'",
    )
    _create_enum_if_missing(
        f"{_SCHEMA}.collected_questions_classification_enum",
        "'misconception', 'knowledge_gap', 'unclassified'",
    )

    tenant = _enum("collected_questions_tenant_type_enum", "school", "independent")
    mode = _enum("collected_questions_mode_enum", "lecture", "reference_self_study")
    classification = _enum(
        "collected_questions_classification_enum",
        "misconception",
        "knowledge_gap",
        "unclassified",
    )

    op.create_table(
        "collected_questions",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column("tenant_type", tenant, nullable=False),
        sa.Column("student_user_id", sa.String(length=36), nullable=False),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("mode", mode, nullable=False),
        sa.Column("content_element_ref", sa.String(length=255), nullable=False),
        sa.Column("topic_id", sa.String(length=64), nullable=True),
        sa.Column("classification", classification, nullable=False),
        sa.Column("lecture_question_id", sa.String(length=36), nullable=True),
        sa.Column("source_event_id", sa.String(length=64), nullable=True),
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
        sa.ForeignKeyConstraint(
            ["student_user_id"],
            [f"{_SCHEMA}.users.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["lecture_question_id"],
            [f"{_SCHEMA}.student_questions.id"],
            ondelete="SET NULL",
        ),
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_collected_questions_student_user_id",
        "collected_questions",
        ["student_user_id"],
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_collected_questions_lecture_question_id",
        "collected_questions",
        ["lecture_question_id"],
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_collected_questions_topic_id",
        "collected_questions",
        ["topic_id"],
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_collected_questions_mode",
        "collected_questions",
        ["mode"],
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_collected_questions_deleted_at",
        "collected_questions",
        ["deleted_at"],
        schema=_SCHEMA,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_collected_questions_deleted_at",
        table_name="collected_questions",
        schema=_SCHEMA,
    )
    op.drop_index(
        "ix_collected_questions_mode",
        table_name="collected_questions",
        schema=_SCHEMA,
    )
    op.drop_index(
        "ix_collected_questions_topic_id",
        table_name="collected_questions",
        schema=_SCHEMA,
    )
    op.drop_index(
        "ix_collected_questions_lecture_question_id",
        table_name="collected_questions",
        schema=_SCHEMA,
    )
    op.drop_index(
        "ix_collected_questions_student_user_id",
        table_name="collected_questions",
        schema=_SCHEMA,
    )
    op.drop_table("collected_questions", schema=_SCHEMA)
    op.execute(f"DROP TYPE IF EXISTS {_SCHEMA}.collected_questions_classification_enum")
    op.execute(f"DROP TYPE IF EXISTS {_SCHEMA}.collected_questions_mode_enum")
    op.execute(f"DROP TYPE IF EXISTS {_SCHEMA}.collected_questions_tenant_type_enum")
