"""Subscription Tiers service — business logic for tier management."""

from __future__ import annotations

import json
from datetime import datetime, timezone

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    PreconditionFailedError,
    ValidationError,
)
from app.features.subscriptions.models import SubscriberType, SubscriptionTier, TierStatus
from app.features.subscriptions.repository import SubscriptionRepository
from app.features.subscriptions.schemas import (
    SubscriptionStateRead,
    SubscriptionTierCreate,
    SubscriptionTierUpdate,
    SubscriptionUpgradeRead,
)
from app.features.users.repository import UserRepository
from app.infrastructure.audit.log import audit
from app.infrastructure.notifications.system import notify_all_platform_admins

logger = structlog.get_logger(__name__)

_MAX_TIERS_PER_SCOPE = 10
_MAX_CAPS_BYTES = 16 * 1024


def _validate_caps(caps: dict[str, object] | None) -> None:
    """Reject non-object or oversized caps JSON (Flow 13 §5.1 / §6)."""
    if caps is None:
        return
    try:
        encoded = json.dumps(caps, separators=(",", ":")).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValidationError("Caps must be valid JSON") from exc
    if len(encoded) > _MAX_CAPS_BYTES:
        raise ValidationError("Caps JSON exceeds the 16 KB launch limit")


class SubscriptionService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repo = SubscriptionRepository(session)
        self._users = UserRepository(session)

    async def list_tiers(self) -> list[SubscriptionTier]:
        """List all non-deleted subscription tiers."""
        return await self._repo.list_tiers()

    async def list_published_for_caller(self, role: str) -> list[SubscriptionTier]:
        """Scope-filtered published tiers for District/School (and Platform) admins."""
        if role == "platform_admin":
            tiers = await self._repo.list_tiers()
            return [t for t in tiers if t.is_active and t.status == TierStatus.PUBLISHED]
        if role == "district_admin":
            return await self._repo.list_published_for_scope(SubscriberType.DISTRICT)
        if role == "school_admin":
            return await self._repo.list_published_for_scope(SubscriberType.SCHOOL)
        raise PermissionDeniedError("Tier list is limited to District and School admins")

    async def _district_subscription_exists(self, district_id: str | None) -> bool:
        if not district_id:
            return False
        row = await self._repo.get_subscription_for(SubscriberType.DISTRICT, district_id)
        return row is not None

    async def _resolve_district_id(
        self, *, district_id: str | None, school_id: str | None
    ) -> str | None:
        if district_id:
            return district_id
        if not school_id:
            return None
        return await self._repo.get_district_id_for_school(school_id)

    async def read_own_state(
        self,
        *,
        role: str,
        district_id: str | None,
        school_id: str | None,
    ) -> SubscriptionStateRead:
        """Return own subscription state. Launch table is empty → no_subscription."""
        if role == "district_admin":
            if not district_id:
                raise NotFoundError("Not found")
            return SubscriptionStateRead(
                status="no_subscription",
                subscriber_type="district",
                subscriber_id=district_id,
                upgrade_allowed=True,
                inherited_from_district=False,
            )
        if role in {"school_admin", "coordinator", "platform_admin"}:
            if role != "platform_admin" and not school_id:
                raise NotFoundError("Not found")
            resolved_district = await self._resolve_district_id(
                district_id=district_id, school_id=school_id
            )
            inherited = await self._district_subscription_exists(resolved_district)
            school_can_upgrade = role == "school_admin" and not inherited
            return SubscriptionStateRead(
                status="no_subscription",
                subscriber_type="school" if school_id else None,
                subscriber_id=school_id,
                upgrade_allowed=school_can_upgrade,
                inherited_from_district=inherited,
            )
        raise PermissionDeniedError("Subscription state is not visible to this role")

    async def attempt_upgrade(
        self,
        *,
        role: str,
        district_id: str | None,
        school_id: str | None,
    ) -> SubscriptionUpgradeRead:
        """Launch Upgrade is a no-op. Inherited school upgrades fail closed."""
        if role == "district_admin":
            if not district_id:
                raise NotFoundError("Not found")
            return SubscriptionUpgradeRead(coming_soon=True, upgrade_allowed=True)
        if role != "school_admin":
            raise PermissionDeniedError("Upgrade is limited to District and School admins")
        if not school_id:
            raise NotFoundError("Not found")
        resolved_district = await self._resolve_district_id(
            district_id=district_id, school_id=school_id
        )
        if await self._district_subscription_exists(resolved_district):
            raise PreconditionFailedError("Your district already has a subscription.")
        return SubscriptionUpgradeRead(coming_soon=True, upgrade_allowed=True)

    async def get_tier(self, id: str) -> SubscriptionTier:
        """Fetch a tier by ID; raises NotFoundError if missing or soft-deleted."""
        tier = await self._repo.get_tier_by_id(id)
        if tier is None or tier.deleted_at is not None:
            raise NotFoundError(f"Subscription tier '{id}' not found")
        return tier

    async def _resolve_actor_user_id(self, actor_sub: str) -> str | None:
        user = await self._users.get_by_authentik_id(actor_sub)
        if user is not None:
            return user.id
        by_id = await self._users.get_by_id(actor_sub)
        return by_id.id if by_id is not None else None

    async def create_tier(
        self,
        payload: SubscriptionTierCreate,
        created_by: str,
        actor_role: str = "platform_admin",
    ) -> SubscriptionTier:
        """Create a new subscription tier; raises ConflictError on slug collision."""
        _validate_caps(payload.caps)
        existing = await self._repo.get_tier_by_slug(payload.slug)
        if existing is not None:
            raise ConflictError(f"A subscription tier with slug '{payload.slug}' already exists")

        scope_count = await self._repo.count_by_applies_to(payload.applies_to)
        if scope_count >= _MAX_TIERS_PER_SCOPE:
            raise ValidationError(
                f"At most {_MAX_TIERS_PER_SCOPE} tiers are allowed per applies_to scope"
            )

        creator_id = await self._resolve_actor_user_id(created_by)
        tier = SubscriptionTier(
            name=payload.name,
            slug=payload.slug,
            description=payload.description,
            applies_to=payload.applies_to,
            pricing_monthly_pkr=payload.pricing_monthly_pkr,
            caps=payload.caps,
            is_active=True,
            currency="PKR",
            status=TierStatus.PUBLISHED,
            created_by_user_id=creator_id,
        )
        created = await self._repo.create_tier(tier)
        await audit(
            session=self._session,
            action="subscription_tier.created",
            actor_id=created_by,
            actor_role=actor_role,
            target_type="subscription_tier",
            target_id=created.id,
            metadata={"slug": created.slug, "applies_to": str(created.applies_to)},
        )
        await notify_all_platform_admins(
            self._session,
            template_key="system.subscription_tier_created",
            metadata={"tier_id": created.id, "slug": created.slug},
            params={"tier_name": created.name},
        )
        logger.info(
            "subscription_tier_created",
            tier_id=created.id,
            slug=created.slug,
            by=created_by,
        )
        return created

    async def update_tier(
        self,
        id: str,
        payload: SubscriptionTierUpdate,
        updated_by: str,
        actor_role: str = "platform_admin",
    ) -> SubscriptionTier:
        """Update mutable fields on a subscription tier."""
        if payload.caps is not None:
            _validate_caps(payload.caps)
        tier = await self.get_tier(id)

        if payload.name is not None:
            tier.name = payload.name
        if payload.description is not None:
            tier.description = payload.description
        if payload.pricing_monthly_pkr is not None:
            tier.pricing_monthly_pkr = payload.pricing_monthly_pkr
        if payload.caps is not None:
            tier.caps = payload.caps
        if payload.is_active is not None:
            tier.is_active = payload.is_active
            if payload.is_active:
                tier.status = TierStatus.PUBLISHED
                tier.deprecated_at = None
            else:
                tier.status = TierStatus.DEPRECATED
                tier.deprecated_at = datetime.now(timezone.utc)

        updated = await self._repo.update_tier(tier)
        action = (
            "subscription_tier.deprecated"
            if payload.is_active is False
            else "subscription_tier.updated"
        )
        await audit(
            session=self._session,
            action=action,
            actor_id=updated_by,
            actor_role=actor_role,
            target_type="subscription_tier",
            target_id=updated.id,
            metadata={"slug": updated.slug},
        )
        logger.info(
            "subscription_tier_updated",
            tier_id=updated.id,
            slug=updated.slug,
            by=updated_by,
        )
        return updated

    async def deprecate_tier(
        self,
        id: str,
        deprecated_by: str,
        actor_role: str = "platform_admin",
    ) -> SubscriptionTier:
        """Mark a tier deprecated without removing the row (Flow 13 §5.1)."""
        tier = await self.get_tier(id)
        changed = tier.status != TierStatus.DEPRECATED or tier.is_active
        if changed:
            tier.is_active = False
            tier.status = TierStatus.DEPRECATED
            tier.deprecated_at = datetime.now(timezone.utc)
            tier = await self._repo.update_tier(tier)
        await audit(
            session=self._session,
            action="subscription_tier.deprecated",
            actor_id=deprecated_by,
            actor_role=actor_role,
            target_type="subscription_tier",
            target_id=tier.id,
            metadata={"slug": tier.slug},
        )
        if changed:
            await notify_all_platform_admins(
                self._session,
                template_key="system.subscription_tier_deprecated",
                metadata={"tier_id": tier.id, "slug": tier.slug},
                params={"tier_name": tier.name},
            )
        logger.info("subscription_tier_deprecated", tier_id=id, slug=tier.slug, by=deprecated_by)
        return tier
