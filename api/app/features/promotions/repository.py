"""Promotion request persistence — T-250."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import not_deleted
from app.features.promotions.models import GradePromotionRequest, GradePromotionRequestStatus


class GradePromotionRequestRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, request_id: str) -> GradePromotionRequest | None:
        result = await self._session.execute(
            select(GradePromotionRequest).where(
                GradePromotionRequest.id == request_id,
                not_deleted(GradePromotionRequest),
            )
        )
        return result.scalar_one_or_none()

    async def get_pending_for_grade(self, initiating_grade_id: str) -> GradePromotionRequest | None:
        result = await self._session.execute(
            select(GradePromotionRequest).where(
                GradePromotionRequest.initiating_grade_id == initiating_grade_id,
                GradePromotionRequest.status == GradePromotionRequestStatus.PENDING_APPROVAL,
                not_deleted(GradePromotionRequest),
            )
        )
        return result.scalar_one_or_none()

    async def list_for_school(
        self,
        school_id: str,
        *,
        status: GradePromotionRequestStatus | None = None,
    ) -> list[GradePromotionRequest]:
        stmt = select(GradePromotionRequest).where(
            GradePromotionRequest.school_id == school_id,
            not_deleted(GradePromotionRequest),
        )
        if status is not None:
            stmt = stmt.where(GradePromotionRequest.status == status)
        stmt = stmt.order_by(GradePromotionRequest.requested_at.desc())
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def list_by_status(
        self, status: GradePromotionRequestStatus
    ) -> list[GradePromotionRequest]:
        """Platform-wide list for beat sweeps (T-255)."""
        result = await self._session.execute(
            select(GradePromotionRequest).where(
                GradePromotionRequest.status == status,
                not_deleted(GradePromotionRequest),
            )
        )
        return list(result.scalars().all())

    async def create(self, request: GradePromotionRequest) -> GradePromotionRequest:
        self._session.add(request)
        await self._session.flush()
        return request

    async def update(self, request: GradePromotionRequest) -> GradePromotionRequest:
        await self._session.flush()
        return request
