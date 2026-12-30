"""School migration: collection #72 stamp + idempotency key (T-270).

Revision ID: school_0092
Revises: school_0091
Create Date: 2026-12-30

Purpose: ``teacher_activity_share`` on ``school.collected_questions`` and a
unique ``source_event_id`` so consumer replays do not duplicate rows.
Risk: low — additive nullable enum + unique index.
Reversible: yes

Hand-reviewed from ``alembic revision --autogenerate`` (model-first; drift pruned).
"""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "school_0092"
down_revision: str = "school_0091"
branch_labels: tuple[()] = ()
depends_on: str | None = None

_SCHEMA = "school"


def upgrade() -> None:
    op.execute(
        f"""
        DO $$ BEGIN
            CREATE TYPE {_SCHEMA}.collected_questions_teacher_share_enum
                AS ENUM ('share', 'private');
        EXCEPTION
            WHEN duplicate_object THEN NULL;
        END $$;
        """
    )
    share = postgresql.ENUM(
        "share",
        "private",
        name="collected_questions_teacher_share_enum",
        schema=_SCHEMA,
        create_type=False,
    )
    op.add_column(
        "collected_questions",
        sa.Column("teacher_activity_share", share, nullable=True),
        schema=_SCHEMA,
    )
    op.create_index(
        "uq_collected_questions_source_event_id",
        "collected_questions",
        ["source_event_id"],
        unique=True,
        schema=_SCHEMA,
    )


def downgrade() -> None:
    op.drop_index(
        "uq_collected_questions_source_event_id",
        table_name="collected_questions",
        schema=_SCHEMA,
    )
    op.drop_column("collected_questions", "teacher_activity_share", schema=_SCHEMA)
    op.execute(f"DROP TYPE IF EXISTS {_SCHEMA}.collected_questions_teacher_share_enum")
