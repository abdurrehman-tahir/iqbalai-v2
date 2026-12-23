"""Scoped subscription reads for District / School Admin — T-263."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import (
    get_current_user,
    get_db,
    require_role,
    require_school_tenant,
)
from app.core.exceptions import PermissionDeniedError
from app.core.responses import SuccessEnvelope, success
from app.features.subscriptions.schemas import (
    SubscriptionStateRead,
    SubscriptionTierRead,
    SubscriptionUpgradeRead,
)
from app.features.subscriptions.service import SubscriptionService

router = APIRouter(tags=["subscriptions"])

_LIST_ROLES = frozenset({"platform_admin", "district_admin", "school_admin"})
_STATE_ROLES = frozenset({"platform_admin", "district_admin", "school_admin", "coordinator"})
_UPGRADE_ROLES = frozenset({"district_admin", "school_admin"})


@router.get(
    "/subscription-tiers",
    response_model=SuccessEnvelope[list[SubscriptionTierRead]],
    operation_id="list_scoped_subscription_tiers",
    summary="List published subscription tiers for the caller's scope",
    dependencies=[require_school_tenant(), require_role("school_admin")],
)
async def list_scoped_tiers(
    claims: dict[str, object] = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    role = str(claims.get("role", ""))
    if role not in _LIST_ROLES:
        raise PermissionDeniedError("Tier list is limited to District and School admins")
    svc = SubscriptionService(db)
    tiers = await svc.list_published_for_caller(role)
    return success([SubscriptionTierRead.model_validate(t).model_dump() for t in tiers])


@router.get(
    "/subscriptions/me",
    response_model=SuccessEnvelope[SubscriptionStateRead],
    operation_id="get_own_subscription_state",
    summary="Read the caller's own subscription state",
    dependencies=[require_school_tenant(), require_role("coordinator")],
)
async def get_own_subscription_state(
    claims: dict[str, object] = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    role = str(claims.get("role", ""))
    if role not in _STATE_ROLES:
        raise PermissionDeniedError("Subscription state is not visible to this role")
    district_id = claims.get("district_id")
    school_id = claims.get("school_id")
    svc = SubscriptionService(db)
    state = await svc.read_own_state(
        role=role,
        district_id=str(district_id) if district_id else None,
        school_id=str(school_id) if school_id else None,
    )
    return success(state.model_dump())


@router.post(
    "/subscriptions/upgrade",
    response_model=SuccessEnvelope[SubscriptionUpgradeRead],
    operation_id="attempt_subscription_upgrade",
    summary="Launch Upgrade placeholder — never writes a subscription row",
    dependencies=[require_school_tenant(), require_role("school_admin")],
)
async def attempt_subscription_upgrade(
    claims: dict[str, object] = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    role = str(claims.get("role", ""))
    if role not in _UPGRADE_ROLES:
        raise PermissionDeniedError("Upgrade is limited to District and School admins")
    district_id = claims.get("district_id")
    school_id = claims.get("school_id")
    svc = SubscriptionService(db)
    result = await svc.attempt_upgrade(
        role=role,
        district_id=str(district_id) if district_id else None,
        school_id=str(school_id) if school_id else None,
    )
    return success(result.model_dump())
