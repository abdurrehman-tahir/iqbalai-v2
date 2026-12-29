"""School migration: record classifier prompt version (T-271).

Revision ID: school_0093
Revises: school_0092
Create Date: 2026-12-30

Purpose: ``classifier_prompt_version`` on ``school.collected_questions``.
Risk: low — additive nullable column.
Reversible: yes

Hand-reviewed from ``alembic revision --autogenerate`` (model-first; drift pruned).
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision: str = "school_0093"
down_revision: str = "school_0092"
branch_labels: tuple[()] = ()
depends_on: str | None = None

_SCHEMA = "school"


def upgrade() -> None:
    op.add_column(
        "collected_questions",
        sa.Column("classifier_prompt_version", sa.String(length=64), nullable=True),
        schema=_SCHEMA,
    )


def downgrade() -> None:
    op.drop_column("collected_questions", "classifier_prompt_version", schema=_SCHEMA)
