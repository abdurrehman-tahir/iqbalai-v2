"""Subscription Tiers repository — all DB queries for tiers."""

from __future__ import annotations

from datetime import datetime, timezone

import structlog
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import not_deleted
from app.features.schools.models import School
from app.features.subscriptions.models import (
    SubscriberType,
    Subscription,
    SubscriptionTier,
    TierStatus,
)

logger = structlog.get_logger(__name__)


class SubscriptionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_tiers(self) -> list[SubscriptionTier]:
        """Return all non-soft-deleted tiers."""
        result = await self._session.execute(
            select(SubscriptionTier).where(not_deleted(SubscriptionTier))
        )
        return list(result.scalars().all())

    async def get_tier_by_id(self, id: str) -> SubscriptionTier | None:
        result = await self._session.execute(
            select(SubscriptionTier).where(SubscriptionTier.id == id)
        )
        return result.scalar_one_or_none()

    async def get_tier_by_slug(self, slug: str) -> SubscriptionTier | None:
        result = await self._session.execute(
            select(SubscriptionTier).where(SubscriptionTier.slug == slug)
        )
        return result.scalar_one_or_none()

    async def list_published_for_scope(
        self, applies_to: SubscriberType | str
    ) -> list[SubscriptionTier]:
        """Published, active tiers for one role-scope (District/School read path)."""
        result = await self._session.execute(
            select(SubscriptionTier).where(
                SubscriptionTier.applies_to == applies_to,
                SubscriptionTier.is_active.is_(True),
                SubscriptionTier.status == TierStatus.PUBLISHED,
                not_deleted(SubscriptionTier),
            )
        )
        return list(result.scalars().all())

    async def count_subscriptions(self) -> int:
        result = await self._session.execute(select(func.count()).select_from(Subscription))
        return int(result.scalar_one())

    async def get_subscription_for(
        self, subscriber_type: SubscriberType | str, subscriber_id: str
    ) -> Subscription | None:
        result = await self._session.execute(
            select(Subscription).where(
                Subscription.subscriber_type == subscriber_type,
                Subscription.subscriber_id == subscriber_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_district_id_for_school(self, school_id: str) -> str | None:
        """Resolve a school's parent district for Q1 inheritance checks."""
        result = await self._session.execute(
            select(School.district_id).where(School.id == school_id)
        )
        value = result.scalar_one_or_none()
        return str(value) if value is not None else None

    async def count_by_applies_to(self, applies_to: SubscriberType | str) -> int:
        """Count non-deleted tiers in one role-scope (Flow 13 launch cap of 10)."""
        result = await self._session.execute(
            select(func.count())
            .select_from(SubscriptionTier)
            .where(
                SubscriptionTier.applies_to == applies_to,
                not_deleted(SubscriptionTier),
            )
        )
        return int(result.scalar_one())

    async def create_tier(self, tier: SubscriptionTier) -> SubscriptionTier:
        self._session.add(tier)
        await self._session.commit()
        await self._session.refresh(tier)
        return tier

    async def update_tier(self, tier: SubscriptionTier) -> SubscriptionTier:
        await self._session.commit()
        await self._session.refresh(tier)
        return tier

    async def soft_delete_tier(self, tier: SubscriptionTier) -> None:
        tier.deleted_at = datetime.now(timezone.utc)
        await self._session.commit()
