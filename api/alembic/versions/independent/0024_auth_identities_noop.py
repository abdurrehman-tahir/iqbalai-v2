"""Independent head marker: public auth tables owned by school_0087 (M-24 T-279).

Revision ID: independent_0024
Revises: independent_0023

No DDL — ``public.auth_*`` tables are created once from the school migration chain.
"""

from __future__ import annotations

revision: str = "independent_0024"
down_revision: str = "independent_0023"
branch_labels: tuple[()] = ()
depends_on: str | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
