"""T-260 — subscription schema alignment to the Flow 13 launch sketch."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from app.db.base import Base
from app.features.subscriptions.models import (
    PaymentStatus,
    Subscription,
    SubscriptionPayment,
    SubscriptionStatus,
    SubscriptionTier,
    TierStatus,
)
from app.features.subscriptions.schemas import SubscriptionTierRead

_MIGRATION = (
    Path(__file__).resolve().parents[4]
    / "alembic"
    / "versions"
    / "school"
    / "0086_subscription_schema_align.py"
)

_TIER_SKETCH_COLUMNS = frozenset(
    {
        "currency",
        "status",
        "created_by_user_id",
        "deprecated_at",
        "applies_to",
        "is_active",
    }
)
_SUBSCRIPTION_SKETCH_COLUMNS = frozenset(
    {
        "district_id",
        "school_id",
        "current_period_start",
        "current_period_end",
        "grace_until",
        "cancelled_at",
        "subscriber_type",
        "subscriber_id",
        "starts_at",
    }
)
_PAYMENT_SKETCH_COLUMNS = frozenset({"currency", "failure_reason"})


def test_tier_lifecycle_enum_matches_flow_13() -> None:
    assert {s.value for s in TierStatus} == {"draft", "published", "deprecated"}


def test_subscription_status_includes_launch_sketch_values() -> None:
    values = {s.value for s in SubscriptionStatus}
    assert {"pending_payment", "hard_suspended"} <= values
    assert {"pending", "active", "past_due", "cancelled", "expired"} <= values


def test_tables_registered_school_only() -> None:
    for name in ("subscription_tiers", "subscriptions", "subscription_payments"):
        assert f"school.{name}" in Base.metadata.tables
        assert f"independent.{name}" not in Base.metadata.tables


def test_columns_cover_ticket_intent() -> None:
    tiers = {c.name for c in Base.metadata.tables["school.subscription_tiers"].columns}
    subs = {c.name for c in Base.metadata.tables["school.subscriptions"].columns}
    pays = {c.name for c in Base.metadata.tables["school.subscription_payments"].columns}
    assert _TIER_SKETCH_COLUMNS <= tiers
    assert _SUBSCRIPTION_SKETCH_COLUMNS <= subs
    assert _PAYMENT_SKETCH_COLUMNS <= pays


def test_fk_ondelete_and_indexes() -> None:
    tiers = Base.metadata.tables["school.subscription_tiers"]
    subs = Base.metadata.tables["school.subscriptions"]
    tier_fks = {fk.parent.name: fk.ondelete for fk in tiers.foreign_keys}
    sub_fks = {fk.parent.name: fk.ondelete for fk in subs.foreign_keys}
    assert tier_fks["created_by_user_id"] == "SET NULL"
    assert sub_fks["district_id"] == "RESTRICT"
    assert sub_fks["school_id"] == "RESTRICT"
    assert sub_fks["tier_id"] == "RESTRICT"

    tier_indexed = {col.name for idx in tiers.indexes for col in idx.columns}
    sub_indexed = {col.name for idx in subs.indexes for col in idx.columns}
    assert "created_by_user_id" in tier_indexed
    assert "district_id" in sub_indexed
    assert "school_id" in sub_indexed


def test_one_tenant_check_present() -> None:
    checks = {
        c.name
        for c in Base.metadata.tables["school.subscriptions"].constraints
        if c.name is not None
    }
    assert "subscriptions_one_tenant_check" in checks


def test_new_tier_defaults_currency_pkr_and_published() -> None:
    table = Base.metadata.tables["school.subscription_tiers"]
    currency_default = table.c.currency.default
    status_default = table.c.status.default
    assert currency_default is not None
    assert getattr(currency_default, "arg", None) == "PKR"
    assert status_default is not None
    assert getattr(status_default, "arg", None) == TierStatus.PUBLISHED

    tier = SubscriptionTier(
        name="Starter",
        slug="school-starter",
        applies_to="school",
        pricing_monthly_pkr=0,
        currency="PKR",
        status=TierStatus.PUBLISHED,
        is_active=True,
    )
    assert tier.currency == "PKR"
    assert tier.status == TierStatus.PUBLISHED
    assert tier.is_active is True
    assert tier.deprecated_at is None
    assert tier.created_by_user_id is None


def test_subscription_and_payment_round_trip_new_fields() -> None:
    sub = Subscription(
        tier_id="tier-1",
        subscriber_type="school",
        subscriber_id="school-1",
        school_id="school-1",
        status=SubscriptionStatus.PENDING_PAYMENT,
    )
    assert sub.status == SubscriptionStatus.PENDING_PAYMENT
    assert sub.district_id is None
    assert sub.grace_until is None
    assert sub.cancelled_at is None
    assert sub.current_period_start is None

    payment = SubscriptionPayment(
        subscription_id="sub-1",
        amount_pkr=1500,
        currency="PKR",
        status=PaymentStatus.FAILED,
        failure_reason="card_declined",
    )
    assert payment.currency == "PKR"
    assert payment.failure_reason == "card_declined"
    pay_table = Base.metadata.tables["school.subscription_payments"]
    pay_currency_default = pay_table.c.currency.default
    assert pay_currency_default is not None
    assert getattr(pay_currency_default, "arg", None) == "PKR"


def test_existing_tier_read_still_round_trips_m01_fields() -> None:
    tier = SubscriptionTier(
        name="Starter",
        slug="school-starter",
        applies_to="school",
        pricing_monthly_pkr=1000,
        is_active=True,
        created_at=datetime.now(timezone.utc),
    )
    read = SubscriptionTierRead.model_validate(tier)
    assert read.applies_to == "school"
    assert read.is_active is True
    assert read.pricing_monthly_pkr == 1000


def test_migration_revises_0085_and_keeps_billing_tables_empty() -> None:
    text = _MIGRATION.read_text(encoding="utf-8")
    assert 'revision: str = "school_0086"' in text
    assert 'down_revision: str = "school_0085"' in text
    assert "def downgrade()" in text
    assert "currency" in text
    assert "pending_payment" in text
    assert "hard_suspended" in text
    # Launch invariant: this revision must not insert billing rows.
    lowered = text.lower()
    assert "insert into school.subscriptions" not in lowered
    assert "insert into school.subscription_payments" not in lowered
