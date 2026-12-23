"""ORM models for Subscription Tiers, Subscriptions, and Payments — T-022 / T-260.

Schema-only at launch: no Stripe webhook handlers, no billing SDK imports.
Stripe IDs are stored as nullable varchar columns for future integration only.
Per ARCH §3.17: all payment processing is deferred to Phase 2.

T-260 aligns columns to the Flow 13 launch sketch without dropping M-01 fields
the admin UI still reads (`applies_to`, `is_active`, `subscriber_type` /
`subscriber_id`, `starts_at`).
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import AuditMixin, Base, SoftDeleteMixin, _uuid7


class SubscriberType(StrEnum):
    """Who a tier/subscription applies to."""

    DISTRICT = "district"
    SCHOOL = "school"


class TierStatus(StrEnum):
    """Tier catalogue lifecycle per Flow 13 §3.1 (EDITED is published-with-updates)."""

    DRAFT = "draft"
    PUBLISHED = "published"
    DEPRECATED = "deprecated"


class SubscriptionStatus(StrEnum):
    """Lifecycle state of a subscription."""

    PENDING = "pending"
    PENDING_PAYMENT = "pending_payment"
    ACTIVE = "active"
    PAST_DUE = "past_due"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    HARD_SUSPENDED = "hard_suspended"


class PaymentStatus(StrEnum):
    """Outcome of a payment ledger entry."""

    PENDING = "pending"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    REFUNDED = "refunded"


def _pg_enum(enum_cls: type[StrEnum], name: str) -> SAEnum:
    """Postgres-backed enum labels stored as varchar until school_0013 promotes columns.

    values_callable pins stored labels to StrEnum values; native_enum=False matches
    school_0007 varchar columns (create_type=False keeps DDL in Alembic).
    """
    return SAEnum(
        enum_cls,
        name=name,
        schema="school",
        values_callable=lambda e: [m.value for m in e],
        native_enum=False,
        create_type=False,
    )


class SubscriptionTier(AuditMixin, SoftDeleteMixin, Base):
    """Pricing tier catalogue entry (e.g. Starter, Pro, Enterprise).

    applies_to constrains which subscriber type can be assigned this tier.
    caps is a JSON bag of feature limits (e.g. {"max_students": 200, "ai_sessions": 1000}).
    """

    __tablename__ = "subscription_tiers"
    __table_args__ = ({"schema": "school"},)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid7)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    slug: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Determines which subscriber type can use this tier (Flow 13 sketch: applies_to_role)
    applies_to: Mapped[SubscriberType] = mapped_column(
        _pg_enum(SubscriberType, "subscription_tiers_applies_to_enum"), nullable=False
    )
    pricing_monthly_pkr: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # Feature caps stored as JSONB; null means unlimited / no caps defined yet
    caps: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    # Kept for M-01 admin UI; T-261 maps is_active ↔ published/deprecated
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="PKR")
    status: Mapped[TierStatus] = mapped_column(
        SAEnum(
            TierStatus,
            name="subscription_tiers_status_enum",
            schema="school",
            values_callable=lambda items: [item.value for item in items],
            native_enum=True,
            create_type=False,
        ),
        nullable=False,
        default=TierStatus.PUBLISHED,
    )
    created_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("school.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    deprecated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def __init__(self, **kwargs: object) -> None:
        if "id" not in kwargs:
            kwargs["id"] = _uuid7()
        super().__init__(**kwargs)


class Subscription(AuditMixin, Base):
    """Active subscription record linking a subscriber to a tier.

    subscriber_type is "district" or "school"; subscriber_id is the corresponding ID.
    district_id / school_id are the Flow 13 sketch FKs (at most one set).
    stripe_subscription_id is nullable — populated only when Stripe integration ships.
    """

    __tablename__ = "subscriptions"
    __table_args__ = (
        CheckConstraint(
            "NOT (district_id IS NOT NULL AND school_id IS NOT NULL)",
            name="subscriptions_one_tenant_check",
        ),
        {"schema": "school"},
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid7)
    # RESTRICT: a tier in use must not be deleted out from under live subscriptions.
    tier_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("school.subscription_tiers.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    subscriber_type: Mapped[SubscriberType] = mapped_column(
        _pg_enum(SubscriberType, "subscriptions_subscriber_type_enum"), nullable=False
    )
    subscriber_id: Mapped[str] = mapped_column(String(36), nullable=False)
    district_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("school.districts.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    school_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("school.schools.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    status: Mapped[SubscriptionStatus] = mapped_column(
        _pg_enum(SubscriptionStatus, "subscriptions_status_enum"),
        nullable=False,
        default=SubscriptionStatus.PENDING,
    )
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    current_period_start: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    current_period_end: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    grace_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Reserved for Phase 2 Stripe integration; not used at launch
    stripe_subscription_id: Mapped[str | None] = mapped_column(String(255), nullable=True)

    def __init__(self, **kwargs: object) -> None:
        if "id" not in kwargs:
            kwargs["id"] = _uuid7()
        super().__init__(**kwargs)


class SubscriptionPayment(AuditMixin, Base):
    """Immutable payment ledger entry for a subscription.

    stripe_payment_intent_id is nullable — populated only when Stripe integration ships.
    status: pending | succeeded | failed | refunded.
    """

    __tablename__ = "subscription_payments"
    __table_args__ = ({"schema": "school"},)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid7)
    # CASCADE: payment ledger rows belong to their subscription's lifecycle.
    subscription_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("school.subscriptions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    amount_pkr: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="PKR")
    # Reserved for Phase 2 Stripe integration
    stripe_payment_intent_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[PaymentStatus] = mapped_column(
        _pg_enum(PaymentStatus, "subscription_payments_status_enum"),
        nullable=False,
        default=PaymentStatus.PENDING,
    )
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)

    def __init__(self, **kwargs: object) -> None:
        if "id" not in kwargs:
            kwargs["id"] = _uuid7()
        super().__init__(**kwargs)
