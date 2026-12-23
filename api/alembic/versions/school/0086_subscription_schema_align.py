"""Align subscription tables to the Flow 13 launch sketch (T-260).

Revision ID: school_0086
Revises: school_0085
Create Date: 2026-12-22

Purpose: Additive Flow 13 columns on the M-01 subscription tables — tier
lifecycle/currency/creator, subscription period + tenant FKs, payment
currency + failure_reason. Keeps live M-01 columns (`applies_to`,
`is_active`, `subscriber_type`/`subscriber_id`). Autogenerate was reviewed
and unrelated schema-compare noise was dropped (ARCH §4.12).
Risk: low — additive columns; billing tables stay empty at launch.
Reversible: yes (Postgres cannot drop enum labels; extra status values
remain on `subscriptions_status_enum` after downgrade).
"""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "school_0086"
down_revision: str = "school_0085"
branch_labels: tuple[()] = ()
depends_on: str | None = None

_SCHEMA = "school"
_TIER_STATUS_ENUM = "subscription_tiers_status_enum"
_TIER_STATUS_VALUES = ("draft", "published", "deprecated")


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
    values_sql = ", ".join(f"'{v}'" for v in _TIER_STATUS_VALUES)
    _create_enum_if_missing(f"{_SCHEMA}.{_TIER_STATUS_ENUM}", values_sql)

    # Native labels added in place; ORM still stores subscription status as varchar
    # (native_enum=False) while the live column is the school_0013 Postgres enum.
    op.execute(
        "ALTER TYPE school.subscriptions_status_enum " "ADD VALUE IF NOT EXISTS 'pending_payment'"
    )
    op.execute(
        "ALTER TYPE school.subscriptions_status_enum " "ADD VALUE IF NOT EXISTS 'hard_suspended'"
    )

    op.add_column(
        "subscription_tiers",
        sa.Column("currency", sa.String(length=3), nullable=False, server_default="PKR"),
        schema=_SCHEMA,
    )
    op.add_column(
        "subscription_tiers",
        sa.Column(
            "status",
            postgresql.ENUM(
                *_TIER_STATUS_VALUES,
                name=_TIER_STATUS_ENUM,
                schema=_SCHEMA,
                create_type=False,
            ),
            nullable=False,
            server_default="published",
        ),
        schema=_SCHEMA,
    )
    op.add_column(
        "subscription_tiers",
        sa.Column("created_by_user_id", sa.String(length=36), nullable=True),
        schema=_SCHEMA,
    )
    op.add_column(
        "subscription_tiers",
        sa.Column("deprecated_at", sa.DateTime(timezone=True), nullable=True),
        schema=_SCHEMA,
    )
    op.execute(
        """
        UPDATE school.subscription_tiers
        SET status = CASE
            WHEN is_active THEN 'published'::school.subscription_tiers_status_enum
            ELSE 'deprecated'::school.subscription_tiers_status_enum
        END,
        currency = 'PKR'
        """
    )
    op.create_index(
        "ix_subscription_tiers_created_by_user_id",
        "subscription_tiers",
        ["created_by_user_id"],
        schema=_SCHEMA,
    )
    op.create_foreign_key(
        "subscription_tiers_created_by_user_id_fkey",
        "subscription_tiers",
        "users",
        ["created_by_user_id"],
        ["id"],
        source_schema=_SCHEMA,
        referent_schema=_SCHEMA,
        ondelete="SET NULL",
    )

    op.add_column(
        "subscriptions",
        sa.Column("district_id", sa.String(length=36), nullable=True),
        schema=_SCHEMA,
    )
    op.add_column(
        "subscriptions",
        sa.Column("school_id", sa.String(length=36), nullable=True),
        schema=_SCHEMA,
    )
    op.add_column(
        "subscriptions",
        sa.Column("current_period_start", sa.DateTime(timezone=True), nullable=True),
        schema=_SCHEMA,
    )
    op.add_column(
        "subscriptions",
        sa.Column("current_period_end", sa.DateTime(timezone=True), nullable=True),
        schema=_SCHEMA,
    )
    op.add_column(
        "subscriptions",
        sa.Column("grace_until", sa.DateTime(timezone=True), nullable=True),
        schema=_SCHEMA,
    )
    op.add_column(
        "subscriptions",
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_subscriptions_district_id",
        "subscriptions",
        ["district_id"],
        schema=_SCHEMA,
    )
    op.create_index(
        "ix_subscriptions_school_id",
        "subscriptions",
        ["school_id"],
        schema=_SCHEMA,
    )
    op.create_foreign_key(
        "subscriptions_district_id_fkey",
        "subscriptions",
        "districts",
        ["district_id"],
        ["id"],
        source_schema=_SCHEMA,
        referent_schema=_SCHEMA,
        ondelete="RESTRICT",
    )
    op.create_foreign_key(
        "subscriptions_school_id_fkey",
        "subscriptions",
        "schools",
        ["school_id"],
        ["id"],
        source_schema=_SCHEMA,
        referent_schema=_SCHEMA,
        ondelete="RESTRICT",
    )
    op.create_check_constraint(
        "subscriptions_one_tenant_check",
        "subscriptions",
        "NOT (district_id IS NOT NULL AND school_id IS NOT NULL)",
        schema=_SCHEMA,
    )

    op.add_column(
        "subscription_payments",
        sa.Column("currency", sa.String(length=3), nullable=False, server_default="PKR"),
        schema=_SCHEMA,
    )
    op.add_column(
        "subscription_payments",
        sa.Column("failure_reason", sa.String(length=500), nullable=True),
        schema=_SCHEMA,
    )


def downgrade() -> None:
    op.drop_column("subscription_payments", "failure_reason", schema=_SCHEMA)
    op.drop_column("subscription_payments", "currency", schema=_SCHEMA)

    op.drop_constraint(
        "subscriptions_one_tenant_check",
        "subscriptions",
        schema=_SCHEMA,
        type_="check",
    )
    op.drop_constraint(
        "subscriptions_school_id_fkey",
        "subscriptions",
        schema=_SCHEMA,
        type_="foreignkey",
    )
    op.drop_constraint(
        "subscriptions_district_id_fkey",
        "subscriptions",
        schema=_SCHEMA,
        type_="foreignkey",
    )
    op.drop_index("ix_subscriptions_school_id", table_name="subscriptions", schema=_SCHEMA)
    op.drop_index("ix_subscriptions_district_id", table_name="subscriptions", schema=_SCHEMA)
    op.drop_column("subscriptions", "cancelled_at", schema=_SCHEMA)
    op.drop_column("subscriptions", "grace_until", schema=_SCHEMA)
    op.drop_column("subscriptions", "current_period_end", schema=_SCHEMA)
    op.drop_column("subscriptions", "current_period_start", schema=_SCHEMA)
    op.drop_column("subscriptions", "school_id", schema=_SCHEMA)
    op.drop_column("subscriptions", "district_id", schema=_SCHEMA)

    op.drop_constraint(
        "subscription_tiers_created_by_user_id_fkey",
        "subscription_tiers",
        schema=_SCHEMA,
        type_="foreignkey",
    )
    op.drop_index(
        "ix_subscription_tiers_created_by_user_id",
        table_name="subscription_tiers",
        schema=_SCHEMA,
    )
    op.drop_column("subscription_tiers", "deprecated_at", schema=_SCHEMA)
    op.drop_column("subscription_tiers", "created_by_user_id", schema=_SCHEMA)
    op.drop_column("subscription_tiers", "status", schema=_SCHEMA)
    op.drop_column("subscription_tiers", "currency", schema=_SCHEMA)
    op.execute(f"DROP TYPE IF EXISTS {_SCHEMA}.{_TIER_STATUS_ENUM}")
