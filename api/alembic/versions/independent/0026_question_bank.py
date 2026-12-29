"""Independent migration: question bank (T-268).

Revision ID: independent_0026
Revises: independent_0025
Create Date: 2026-12-29

Purpose: ``independent.question_bank`` — mirrors school_0089.
Risk: low — additive table + enums.
Reversible: yes

Hand-reviewed from ``alembic revision --autogenerate`` (model-first; drift pruned).
"""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "independent_0026"
down_revision: str = "independent_0025"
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


def _enum(name: str, *values: str) -> postgresql.ENUM:
    return postgresql.ENUM(*values, name=name, schema=_SCHEMA, create_type=False)


def upgrade() -> None:
    _create_enum_if_missing(
        f"{_SCHEMA}.question_bank_tenant_type_enum",
        "'school', 'independent'",
    )
    _create_enum_if_missing(
        f"{_SCHEMA}.question_bank_difficulty_enum",
        "'foundational', 'conceptual', 'applied', 'grade_default'",
    )
    _create_enum_if_missing(
        f"{_SCHEMA}.question_bank_bloom_level_enum",
        "'remember', 'understand', 'apply', 'analyse', 'evaluate', 'create'",
    )
    _create_enum_if_missing(
        f"{_SCHEMA}.question_bank_source_enum",
        "'quiz', 'collected', 'generated'",
    )

    tenant = _enum("question_bank_tenant_type_enum", "school", "independent")
    difficulty = _enum(
        "question_bank_difficulty_enum",
        "foundational",
        "conceptual",
        "applied",
        "grade_default",
    )
    bloom = _enum(
        "question_bank_bloom_level_enum",
        "remember",
        "understand",
        "apply",
        "analyse",
        "evaluate",
        "create",
    )
    source = _enum("question_bank_source_enum", "quiz", "collected", "generated")

    op.create_table(
        "question_bank",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column("tenant_type", tenant, nullable=False),
        sa.Column("tenant_scope", sa.String(length=128), nullable=False),
        sa.Column("topic_id", sa.String(length=64), nullable=True),
        sa.Column("difficulty", difficulty, nullable=False),
        sa.Column("bloom_level", bloom, nullable=True),
        sa.Column("source", source, nullable=False),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("answer_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("embedding_ref", sa.String(length=128), nullable=True),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("source_ref", sa.String(length=36), nullable=True),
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
        sa.UniqueConstraint(
            "tenant_scope",
            "content_hash",
            name="question_bank_scope_content_hash_uq",
        ),
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_question_bank_tenant_scope",
        "question_bank",
        ["tenant_scope"],
        schema=_SCHEMA,
    )
    op.create_index("ix_question_bank_topic_id", "question_bank", ["topic_id"], schema=_SCHEMA)
    op.create_index("ix_question_bank_source", "question_bank", ["source"], schema=_SCHEMA)
    op.create_index(
        "ix_question_bank_deleted_at",
        "question_bank",
        ["deleted_at"],
        schema=_SCHEMA,
    )


def downgrade() -> None:
    op.drop_index("ix_question_bank_deleted_at", table_name="question_bank", schema=_SCHEMA)
    op.drop_index("ix_question_bank_source", table_name="question_bank", schema=_SCHEMA)
    op.drop_index("ix_question_bank_topic_id", table_name="question_bank", schema=_SCHEMA)
    op.drop_index("ix_question_bank_tenant_scope", table_name="question_bank", schema=_SCHEMA)
    op.drop_table("question_bank", schema=_SCHEMA)
    op.execute(f"DROP TYPE IF EXISTS {_SCHEMA}.question_bank_source_enum")
    op.execute(f"DROP TYPE IF EXISTS {_SCHEMA}.question_bank_bloom_level_enum")
    op.execute(f"DROP TYPE IF EXISTS {_SCHEMA}.question_bank_difficulty_enum")
    op.execute(f"DROP TYPE IF EXISTS {_SCHEMA}.question_bank_tenant_type_enum")
