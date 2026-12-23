"""Subscription Tiers API endpoints — T-022 (Platform Admin only)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db, require_role
from app.core.responses import DeletedResponse, SuccessEnvelope, success
from app.features.subscriptions.schemas import (
    SubscriptionTierCreate,
    SubscriptionTierRead,
    SubscriptionTierUpdate,
)
from app.features.subscriptions.service import SubscriptionService

router = APIRouter(prefix="/admin/subscription-tiers", tags=["subscriptions"])


@router.get(
    "/",
    response_model=SuccessEnvelope[list[SubscriptionTierRead]],
    operation_id="list_subscription_tiers",
    summary="List all subscription tiers",
    dependencies=[require_role("platform_admin")],
)
async def list_tiers(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    svc = SubscriptionService(db)
    tiers = await svc.list_tiers()
    return success([SubscriptionTierRead.model_validate(t).model_dump() for t in tiers])


@router.post(
    "/",
    response_model=SuccessEnvelope[SubscriptionTierRead],
    operation_id="create_subscription_tier",
    summary="Create a new subscription tier",
    status_code=201,
    dependencies=[require_role("platform_admin")],
)
async def create_tier(
    payload: SubscriptionTierCreate,
    claims: dict[str, object] = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    svc = SubscriptionService(db)
    tier = await svc.create_tier(
        payload,
        created_by=str(claims.get("sub", "")),
        actor_role=str(claims.get("role", "platform_admin")),
    )
    return success(SubscriptionTierRead.model_validate(tier).model_dump())


@router.get(
    "/{tier_id}",
    response_model=SuccessEnvelope[SubscriptionTierRead],
    operation_id="get_subscription_tier",
    summary="Get a single subscription tier",
    dependencies=[require_role("platform_admin")],
)
async def get_tier(
    tier_id: str,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    svc = SubscriptionService(db)
    tier = await svc.get_tier(tier_id)
    return success(SubscriptionTierRead.model_validate(tier).model_dump())


@router.put(
    "/{tier_id}",
    response_model=SuccessEnvelope[SubscriptionTierRead],
    operation_id="update_subscription_tier",
    summary="Update a subscription tier",
    dependencies=[require_role("platform_admin")],
)
async def update_tier(
    tier_id: str,
    payload: SubscriptionTierUpdate,
    claims: dict[str, object] = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    svc = SubscriptionService(db)
    tier = await svc.update_tier(
        tier_id,
        payload,
        updated_by=str(claims.get("sub", "")),
        actor_role=str(claims.get("role", "platform_admin")),
    )
    return success(SubscriptionTierRead.model_validate(tier).model_dump())


@router.post(
    "/{tier_id}/deprecate",
    response_model=SuccessEnvelope[SubscriptionTierRead],
    operation_id="deprecate_subscription_tier",
    summary="Deprecate a subscription tier",
    dependencies=[require_role("platform_admin")],
)
async def deprecate_tier(
    tier_id: str,
    claims: dict[str, object] = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    svc = SubscriptionService(db)
    tier = await svc.deprecate_tier(
        tier_id,
        deprecated_by=str(claims.get("sub", "")),
        actor_role=str(claims.get("role", "platform_admin")),
    )
    return success(SubscriptionTierRead.model_validate(tier).model_dump())


@router.delete(
    "/{tier_id}",
    response_model=SuccessEnvelope[DeletedResponse],
    operation_id="delete_subscription_tier",
    summary="Deprecate a subscription tier (hard delete deferred)",
    dependencies=[require_role("platform_admin")],
)
async def delete_tier(
    tier_id: str,
    claims: dict[str, object] = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    # Flow 13 §5.1: hard delete is deferred; DELETE deprecates and keeps the row.
    svc = SubscriptionService(db)
    await svc.deprecate_tier(
        tier_id,
        deprecated_by=str(claims.get("sub", "")),
        actor_role=str(claims.get("role", "platform_admin")),
    )
    return success({"deleted": True})
