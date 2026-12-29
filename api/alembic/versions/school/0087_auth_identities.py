"""Public auth_identities + auth_email_tokens (M-24 T-279).

Revision ID: school_0087
Revises: school_0086

Purpose: Add ``public.auth_identities`` + ``public.auth_email_tokens`` for
in-house email/password login (subject aligns with legacy ``authentik_id``).
Risk: medium — new cross-tenant tables; one-time cutover via migrate script.
Reversible: yes — drops public auth tables (sessions invalidated).

Cross-tenant login tables live in ``public``; created from the school Alembic head only.
"""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "school_0087"
down_revision: str = "school_0086"
branch_labels: tuple[()] = ()
depends_on: str | None = None

_SCHEMA = "public"


def upgrade() -> None:
    conn = op.get_bind()
    if conn.execute(
        sa.text(
            "SELECT 1 FROM information_schema.tables "
            "WHERE table_schema = 'public' AND table_name = 'auth_identities'"
        )
    ).scalar():
        return

    op.execute(
        sa.text(
            """
            DO $$ BEGIN
              CREATE TYPE public.auth_identities_tenant_type_enum AS ENUM ('school', 'independent');
            EXCEPTION WHEN duplicate_object THEN NULL;
            END $$;
            """
        )
    )
    op.execute(
        sa.text(
            """
            DO $$ BEGIN
              CREATE TYPE public.auth_email_tokens_purpose_enum AS ENUM ('verify_email', 'reset_password');
            EXCEPTION WHEN duplicate_object THEN NULL;
            END $$;
            """
        )
    )

    tenant_type = postgresql.ENUM(
        "school",
        "independent",
        name="auth_identities_tenant_type_enum",
        schema=_SCHEMA,
        create_type=False,
    )
    purpose_type = postgresql.ENUM(
        "verify_email",
        "reset_password",
        name="auth_email_tokens_purpose_enum",
        schema=_SCHEMA,
        create_type=False,
    )

    op.create_table(
        "auth_identities",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("subject", sa.String(length=36), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=512), nullable=True),
        sa.Column("tenant_type", tenant_type, nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("password_changed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_auth_identities_subject",
        "auth_identities",
        ["subject"],
        unique=True,
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_auth_identities_email",
        "auth_identities",
        ["email"],
        unique=True,
        schema=_SCHEMA,
    )

    op.create_table(
        "auth_email_tokens",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "identity_id",
            sa.String(length=36),
            sa.ForeignKey(f"{_SCHEMA}.auth_identities.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("purpose", purpose_type, nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_auth_email_tokens_hash",
        "auth_email_tokens",
        ["token_hash"],
        unique=True,
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_auth_email_tokens_identity_id",
        "auth_email_tokens",
        ["identity_id"],
        unique=False,
        schema=_SCHEMA,
    )


def downgrade() -> None:
    op.drop_table("auth_email_tokens", schema=_SCHEMA)
    op.drop_table("auth_identities", schema=_SCHEMA)
    op.execute(sa.text("DROP TYPE IF EXISTS public.auth_email_tokens_purpose_enum"))
    op.execute(sa.text("DROP TYPE IF EXISTS public.auth_identities_tenant_type_enum"))
