"""Promotion request business logic — T-251."""

from __future__ import annotations

from datetime import datetime, timezone

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import ROLE_HIERARCHY
from app.core.exceptions import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    PreconditionFailedError,
)
from app.features.grades.models import Grade
from app.features.grades.repository import GradeRepository
from app.features.grades.scope import assert_grade_in_scope
from app.features.promotions.models import GradePromotionRequest, GradePromotionRequestStatus
from app.features.promotions.repository import GradePromotionRequestRepository
from app.features.promotions.schemas import (
    GradePromotionRejectRequest,
    GradePromotionRequestCreate,
    GradePromotionRequestRead,
    PromotionRosterStudentRead,
)
from app.features.student_enrollments.repository import StudentEnrollmentRepository
from app.features.users.models import User, UserRole
from app.features.users.repository import UserRepository

logger = structlog.get_logger(__name__)

MAX_PENDING_PER_SCHOOL = 12


class PromotionService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._requests = GradePromotionRequestRepository(session)
        self._grades = GradeRepository(session)
        self._users = UserRepository(session)
        self._enrollments = StudentEnrollmentRepository(session)

    async def _actor(self, actor_id: str) -> User:
        actor = await self._users.get_by_authentik_id(actor_id)
        if actor is None:
            raise PermissionDeniedError()
        return actor

    def _assert_can_initiate(self, actor: User) -> None:
        # Spec matrix: initiate is Coordinator-owned; §6.19 still allows higher within
        # school scope (School Admin+) — ARCH §6.21 uses require_role('coordinator').
        level = ROLE_HIERARCHY.get(actor.role.value, 0)
        if level < ROLE_HIERARCHY["coordinator"]:
            raise PermissionDeniedError()

    async def _get_grade_or_404(self, grade_id: str) -> Grade:
        grade = await self._grades.get_by_id(grade_id)
        if grade is None:
            raise NotFoundError("Grade not found")
        return grade

    async def list_roster(
        self, grade_id: str, claims: dict[str, object], actor_id: str
    ) -> list[PromotionRosterStudentRead]:
        actor = await self._actor(actor_id)
        self._assert_can_initiate(actor)
        grade = await self._get_grade_or_404(grade_id)
        if actor.school_id and grade.school_id != actor.school_id:
            raise NotFoundError("Grade not found")
        assert_grade_in_scope(actor, grade.name)

        enrollments = await self._enrollments.list_active_for_grade(
            grade.id, grade.academic_session
        )
        roster: list[PromotionRosterStudentRead] = []
        for enrollment in enrollments:
            student = await self._users.get_by_id(enrollment.student_user_id)
            if student is None or student.role != UserRole.STUDENT:
                continue
            roster.append(
                PromotionRosterStudentRead(
                    student_user_id=student.id,
                    display_name=student.display_name,
                    email=student.email,
                    section_id=enrollment.section_id,
                )
            )
        return roster

    async def create_request(
        self,
        grade_id: str,
        payload: GradePromotionRequestCreate,
        claims: dict[str, object],
        actor_id: str,
    ) -> GradePromotionRequestRead:
        actor = await self._actor(actor_id)
        self._assert_can_initiate(actor)
        grade = await self._get_grade_or_404(grade_id)
        if actor.school_id and grade.school_id != actor.school_id:
            raise NotFoundError("Grade not found")
        assert_grade_in_scope(actor, grade.name)

        if payload.initiating_grade_id != grade_id:
            raise ConflictError("initiating_grade_id must match path grade_id")

        pending = await self._requests.get_pending_for_grade(grade.id)
        if pending is not None:
            raise ConflictError("A promotion request is already pending for this grade")

        school_id = grade.school_id
        pending_school = await self._requests.list_for_school(
            school_id, status=GradePromotionRequestStatus.PENDING_APPROVAL
        )
        if len(pending_school) >= MAX_PENDING_PER_SCHOOL:
            raise ConflictError(
                f"School already has {MAX_PENDING_PER_SCHOOL} pending promotion requests"
            )

        exclusion = list(dict.fromkeys(payload.exclusion_list))
        enrollments = await self._enrollments.list_active_for_grade(
            grade.id, grade.academic_session
        )
        roster_ids = {e.student_user_id for e in enrollments}
        unknown = [sid for sid in exclusion if sid not in roster_ids]
        if unknown:
            raise ConflictError("exclusion_list contains students not on the active roster")

        now = datetime.now(timezone.utc)
        request = GradePromotionRequest(
            school_id=school_id,
            initiating_grade_id=grade.id,
            initiated_by_user_id=actor.id,
            exclusion_list=exclusion,
            status=GradePromotionRequestStatus.PENDING_APPROVAL,
            requested_at=now,
        )
        await self._requests.create(request)
        await self._session.commit()

        # NATS promotion.requested wired in T-257 — stub log for now.
        logger.info(
            "promotion_requested",
            request_id=request.id,
            grade_id=grade.id,
            exclusion_count=len(exclusion),
            target_grade_name=payload.target_grade_name,
            target_academic_session=payload.target_academic_session,
        )
        return GradePromotionRequestRead.model_validate(request)

    async def get_request(
        self, request_id: str, claims: dict[str, object], actor_id: str
    ) -> GradePromotionRequestRead:
        actor = await self._actor(actor_id)
        level = ROLE_HIERARCHY.get(actor.role.value, 0)
        if level < ROLE_HIERARCHY["coordinator"]:
            raise PermissionDeniedError()

        request = await self._requests.get_by_id(request_id)
        if request is None:
            raise NotFoundError("Promotion request not found")
        if actor.school_id and request.school_id != actor.school_id:
            raise NotFoundError("Promotion request not found")

        grade = await self._get_grade_or_404(request.initiating_grade_id)
        assert_grade_in_scope(actor, grade.name)
        return GradePromotionRequestRead.model_validate(request)

    def _assert_can_approve(self, actor: User) -> None:
        level = ROLE_HIERARCHY.get(actor.role.value, 0)
        if level < ROLE_HIERARCHY["school_admin"]:
            raise PermissionDeniedError()

    def _assert_request_in_actor_scope(self, actor: User, request: GradePromotionRequest) -> None:
        level = ROLE_HIERARCHY.get(actor.role.value, 0)
        if level >= ROLE_HIERARCHY["platform_admin"]:
            return
        if actor.school_id:
            if request.school_id != actor.school_id:
                raise NotFoundError("Promotion request not found")
            return
        if level >= ROLE_HIERARCHY["district_admin"]:
            return
        raise NotFoundError("Promotion request not found")

    async def list_requests(
        self,
        claims: dict[str, object],
        actor_id: str,
        *,
        status: GradePromotionRequestStatus | None = None,
    ) -> list[GradePromotionRequestRead]:
        actor = await self._actor(actor_id)
        self._assert_can_approve(actor)
        if (
            not actor.school_id
            and ROLE_HIERARCHY.get(actor.role.value, 0) < ROLE_HIERARCHY["district_admin"]
        ):
            raise PermissionDeniedError()
        school_id = actor.school_id or ""
        if not school_id:
            # Platform/District without school context: empty until scoped UI ships.
            return []
        rows = await self._requests.list_for_school(school_id, status=status)
        return [GradePromotionRequestRead.model_validate(r) for r in rows]

    async def approve_request(
        self, request_id: str, claims: dict[str, object], actor_id: str
    ) -> GradePromotionRequestRead:
        actor = await self._actor(actor_id)
        self._assert_can_approve(actor)
        request = await self._requests.get_by_id(request_id)
        if request is None:
            raise NotFoundError("Promotion request not found")
        self._assert_request_in_actor_scope(actor, request)
        if request.status != GradePromotionRequestStatus.PENDING_APPROVAL:
            raise PreconditionFailedError("Promotion request is not pending approval")

        now = datetime.now(timezone.utc)
        request.status = GradePromotionRequestStatus.APPROVED
        request.approved_by_user_id = actor.id
        request.approved_at = now
        await self._requests.update(request)
        await self._session.commit()

        # T-253 wires Celery execute_promotion.delay(request.id) here.
        logger.info("promotion_approved_enqueue_stub", request_id=request.id)
        return GradePromotionRequestRead.model_validate(request)

    async def reject_request(
        self,
        request_id: str,
        payload: GradePromotionRejectRequest,
        claims: dict[str, object],
        actor_id: str,
    ) -> GradePromotionRequestRead:
        actor = await self._actor(actor_id)
        self._assert_can_approve(actor)
        request = await self._requests.get_by_id(request_id)
        if request is None:
            raise NotFoundError("Promotion request not found")
        self._assert_request_in_actor_scope(actor, request)
        if request.status != GradePromotionRequestStatus.PENDING_APPROVAL:
            raise PreconditionFailedError("Promotion request is not pending approval")

        now = datetime.now(timezone.utc)
        request.status = GradePromotionRequestStatus.REJECTED
        request.approved_by_user_id = actor.id
        request.approved_at = now
        request.rejection_reason = payload.reason
        await self._requests.update(request)
        await self._session.commit()
        logger.info("promotion_rejected", request_id=request.id)
        return GradePromotionRequestRead.model_validate(request)
