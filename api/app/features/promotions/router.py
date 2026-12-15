"""Promotion initiate + get endpoints — T-251 (ARCH §6.21)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db, require_role
from app.core.responses import SuccessEnvelope, success
from app.features.promotions.schemas import (
    GradePromotionRequestCreate,
    GradePromotionRequestRead,
    PromotionRosterStudentRead,
)
from app.features.promotions.service import PromotionService

grade_router = APIRouter(prefix="/grades/{grade_id}", tags=["promotions"])
request_router = APIRouter(prefix="/promotion-requests", tags=["promotions"])


@grade_router.get(
    "/promotion-roster",
    response_model=SuccessEnvelope[list[PromotionRosterStudentRead]],
    operation_id="list_promotion_roster",
    summary="List active grade roster for promotion exclusion checkboxes",
    dependencies=[require_role("coordinator")],
)
async def list_promotion_roster(
    grade_id: str,
    claims: dict[str, object] = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    svc = PromotionService(db)
    rows = await svc.list_roster(grade_id, claims, actor_id=str(claims.get("sub", "")))
    return success([row.model_dump() for row in rows])


@grade_router.post(
    "/promotion-requests",
    response_model=SuccessEnvelope[GradePromotionRequestRead],
    operation_id="create_promotion_request",
    status_code=201,
    summary="Initiate a grade promotion request with exclusion list",
    dependencies=[require_role("coordinator")],
)
async def create_promotion_request(
    grade_id: str,
    payload: GradePromotionRequestCreate,
    claims: dict[str, object] = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    svc = PromotionService(db)
    result = await svc.create_request(
        grade_id,
        payload,
        claims,
        actor_id=str(claims.get("sub", "")),
    )
    return success(result.model_dump())


@request_router.get(
    "/{request_id}",
    response_model=SuccessEnvelope[GradePromotionRequestRead],
    operation_id="get_promotion_request",
    summary="View a promotion request (scoped coordinator+)",
    dependencies=[require_role("coordinator")],
)
async def get_promotion_request(
    request_id: str,
    claims: dict[str, object] = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    svc = PromotionService(db)
    result = await svc.get_request(request_id, claims, actor_id=str(claims.get("sub", "")))
    return success(result.model_dump())
