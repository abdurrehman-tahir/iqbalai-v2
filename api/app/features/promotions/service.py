"""Promotion request business logic — T-251 / T-252 / T-253."""

from __future__ import annotations

from datetime import datetime, timezone

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.dependencies import ROLE_HIERARCHY
from app.core.exceptions import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    PreconditionFailedError,
)
from app.features.grades.models import Grade, GradeStatus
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
from app.features.promotions.session_labels import next_academic_session, next_grade_name
from app.features.sections.models import DEFAULT_INTERNAL_NAME, Section, SectionStatus
from app.features.sections.repository import SectionRepository
from app.features.student_enrollments.models import StudentEnrollment, StudentEnrollmentStatus
from app.features.student_enrollments.repository import StudentEnrollmentRepository
from app.features.users.models import User, UserAccountStatus, UserRole
from app.features.users.repository import UserRepository

logger = structlog.get_logger(__name__)

MAX_PENDING_PER_SCHOOL = 12
PROMOTION_REMINDER_DAYS = 30
PROMOTION_EXPIRE_DAYS = 60
_REMINDER_REDIS_TTL_SECONDS = 60 * 60 * 24 * 40  # cover the 30→60 window


class PromotionService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._requests = GradePromotionRequestRepository(session)
        self._grades = GradeRepository(session)
        self._users = UserRepository(session)
        self._enrollments = StudentEnrollmentRepository(session)
        self._sections = SectionRepository(session)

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

        from app.infrastructure.audit.log import audit
        from app.infrastructure.events.promotion import publish_promotion_event
        from app.infrastructure.notifications.account import notify_account_event

        await audit(
            session=self._session,
            action="promotion.requested",
            actor_id=actor_id,
            actor_role=actor.role.value,
            target_type="grade_promotion_request",
            target_id=request.id,
            school_id=school_id,
            metadata={"grade_id": grade.id, "exclusion_count": len(exclusion)},
        )
        for admin in await self._users.list_by_school_and_role(school_id, UserRole.SCHOOL_ADMIN):
            if admin.status != UserAccountStatus.ACTIVE:
                continue
            await notify_account_event(
                session=self._session,
                template_key="account.promotion_pending_approval",
                recipient_user_id=admin.authentik_id,
                school_id=school_id,
                params={"request_id": request.id},
            )
        await publish_promotion_event(
            event_type="promotion.requested",
            payload={
                "request_id": request.id,
                "school_id": school_id,
                "grade_id": grade.id,
            },
        )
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

        from app.features.promotions.tasks import execute_promotion
        from app.infrastructure.audit.log import audit
        from app.infrastructure.events.promotion import publish_promotion_event
        from app.infrastructure.notifications.account import notify_account_event

        await audit(
            session=self._session,
            action="promotion.approved",
            actor_id=actor_id,
            actor_role=actor.role.value,
            target_type="grade_promotion_request",
            target_id=request.id,
            school_id=request.school_id,
        )
        initiator = await self._users.get_by_id(request.initiated_by_user_id)
        if initiator is not None:
            await notify_account_event(
                session=self._session,
                template_key="account.promotion_approved",
                recipient_user_id=initiator.authentik_id,
                school_id=request.school_id,
                params={"request_id": request.id},
            )
        await publish_promotion_event(
            event_type="promotion.approved",
            payload={"request_id": request.id, "school_id": request.school_id},
        )

        execute_promotion.delay(
            school_id=request.school_id,
            promotion_request_id=request.id,
        )
        logger.info("promotion_approved_enqueued", request_id=request.id)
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

        from app.infrastructure.audit.log import audit
        from app.infrastructure.notifications.account import notify_account_event

        await audit(
            session=self._session,
            action="promotion.rejected",
            actor_id=actor_id,
            actor_role=actor.role.value,
            target_type="grade_promotion_request",
            target_id=request.id,
            school_id=request.school_id,
            metadata={"reason": payload.reason[:200]},
        )
        initiator = await self._users.get_by_id(request.initiated_by_user_id)
        if initiator is not None:
            await notify_account_event(
                session=self._session,
                template_key="account.promotion_rejected",
                recipient_user_id=initiator.authentik_id,
                school_id=request.school_id,
                params={"request_id": request.id, "reason": payload.reason[:200]},
            )
        logger.info("promotion_rejected", request_id=request.id)
        return GradePromotionRequestRead.model_validate(request)

    async def execute_approved(
        self, *, school_id: str, promotion_request_id: str
    ) -> dict[str, object]:
        """Atomic non-final-grade promotion (T-253). Single commit at the end."""
        request = await self._requests.get_by_id(promotion_request_id)
        if request is None or request.school_id != school_id:
            raise NotFoundError("Promotion request not found")

        if request.status == GradePromotionRequestStatus.EXECUTED:
            return {
                "status": request.status.value,
                "promoted_count": 0,
                "held_back_count": 0,
                "skipped_deactivated": 0,
                "idempotent": True,
            }

        if request.status not in (
            GradePromotionRequestStatus.APPROVED,
            GradePromotionRequestStatus.EXECUTING,
        ):
            raise PreconditionFailedError(
                f"Promotion request status is '{request.status.value}', expected approved"
            )

        initiating = await self._grades.get_by_id(request.initiating_grade_id)
        if initiating is None:
            raise NotFoundError("Initiating grade not found")

        request.status = GradePromotionRequestStatus.EXECUTING
        request.retry_count = int(request.retry_count or 0) + 1
        await self._requests.update(request)

        settings = get_settings()
        if initiating.level_ordinal >= settings.FINAL_GRADE_LEVEL_ORDINAL:
            return await self._execute_final_grade_cascade(
                request=request,
                initiating=initiating,
                school_id=school_id,
            )
        return await self._execute_non_final(
            request=request,
            initiating=initiating,
            school_id=school_id,
        )

    async def _execute_non_final(
        self,
        *,
        request: GradePromotionRequest,
        initiating: Grade,
        school_id: str,
    ) -> dict[str, object]:
        target_session = next_academic_session(initiating.academic_session)
        target_ordinal = initiating.level_ordinal + 1
        target_name = next_grade_name(initiating.name, target_ordinal)

        target_grade = await self._ensure_grade(
            school_id=school_id,
            name=target_name,
            academic_session=target_session,
            level_ordinal=target_ordinal,
            promoted_from_grade_id=initiating.id,
        )
        held_back_grade = await self._ensure_grade(
            school_id=school_id,
            name=initiating.name,
            academic_session=target_session,
            level_ordinal=initiating.level_ordinal,
            promoted_from_grade_id=None,
        )

        target_section = await self._ensure_default_section(target_grade.id)
        held_back_section = await self._ensure_default_section(held_back_grade.id)

        exclusion = set(request.exclusion_list or [])
        enrollments = await self._enrollments.list_active_for_grade(
            initiating.id, initiating.academic_session
        )

        now = datetime.now(timezone.utc)
        promoted_count = 0
        held_back_count = 0
        skipped_deactivated = 0

        for enrollment in enrollments:
            student = await self._users.get_by_id(enrollment.student_user_id)
            if student is None:
                continue
            if student.status == UserAccountStatus.DEACTIVATED:
                skipped_deactivated += 1
                continue

            held_back = enrollment.student_user_id in exclusion
            dest_grade = held_back_grade if held_back else target_grade
            dest_section = held_back_section if held_back else target_section

            existing = await self._enrollments.get_active_by_student_session(
                enrollment.student_user_id, target_session
            )
            if existing is not None:
                continue

            await self._enrollments.add_flush(
                StudentEnrollment(
                    school_id=school_id,
                    student_user_id=enrollment.student_user_id,
                    grade_id=dest_grade.id,
                    section_id=dest_section.id,
                    academic_session=target_session,
                    status=StudentEnrollmentStatus.ACTIVE,
                    enrolled_at=now,
                )
            )
            if held_back:
                held_back_count += 1
            else:
                promoted_count += 1

        request.target_grade_id = target_grade.id
        request.status = GradePromotionRequestStatus.EXECUTED
        request.executed_at = now
        request.failure_reason = None
        await self._requests.update(request)
        await self._session.commit()

        await self._emit_executed_side_effects(
            request=request,
            exclusion=exclusion,
            enrollments=enrollments,
            target_grade_id=target_grade.id,
            promoted_count=promoted_count,
            held_back_count=held_back_count,
        )
        logger.info(
            "promotion_executed",
            request_id=request.id,
            target_grade_id=target_grade.id,
            promoted_count=promoted_count,
            held_back_count=held_back_count,
            skipped_deactivated=skipped_deactivated,
        )
        return {
            "status": request.status.value,
            "promoted_count": promoted_count,
            "held_back_count": held_back_count,
            "skipped_deactivated": skipped_deactivated,
            "target_grade_id": target_grade.id,
            "graduated_count": 0,
            "idempotent": False,
        }

    async def _execute_final_grade_cascade(
        self,
        *,
        request: GradePromotionRequest,
        initiating: Grade,
        school_id: str,
    ) -> dict[str, object]:
        """Final grade: eligible → GraduationService; held-back → new-session same grade."""
        from app.features.graduation.service import GraduationService

        target_session = next_academic_session(initiating.academic_session)
        held_back_grade = await self._ensure_grade(
            school_id=school_id,
            name=initiating.name,
            academic_session=target_session,
            level_ordinal=initiating.level_ordinal,
            promoted_from_grade_id=None,
        )
        held_back_section = await self._ensure_default_section(held_back_grade.id)

        exclusion = set(request.exclusion_list or [])
        enrollments = await self._enrollments.list_active_for_grade(
            initiating.id, initiating.academic_session
        )

        now = datetime.now(timezone.utc)
        graduation = GraduationService(self._session)
        graduated_ids: list[str] = []
        held_back_count = 0
        skipped_deactivated = 0

        for enrollment in enrollments:
            student = await self._users.get_by_id(enrollment.student_user_id)
            if student is None:
                continue
            if student.status == UserAccountStatus.DEACTIVATED:
                skipped_deactivated += 1
                continue

            if enrollment.student_user_id in exclusion:
                existing = await self._enrollments.get_active_by_student_session(
                    enrollment.student_user_id, target_session
                )
                if existing is None:
                    await self._enrollments.add_flush(
                        StudentEnrollment(
                            school_id=school_id,
                            student_user_id=enrollment.student_user_id,
                            grade_id=held_back_grade.id,
                            section_id=held_back_section.id,
                            academic_session=target_session,
                            status=StudentEnrollmentStatus.ACTIVE,
                            enrolled_at=now,
                        )
                    )
                    held_back_count += 1
                continue

            await graduation.apply_school_read_only_graduation(
                enrollment.student_user_id,
                commit=False,
                notify=False,
            )
            graduated_ids.append(enrollment.student_user_id)

        graduated_count = len(graduated_ids)
        # Cohort marker: no next-grade target; count encoded for ops/debug.
        request.target_grade_id = None
        request.status = GradePromotionRequestStatus.EXECUTED
        request.executed_at = now
        request.failure_reason = f"graduation_cohort:{graduated_count}"
        await self._requests.update(request)
        await self._session.commit()

        # Post-commit notifies (best-effort; graduation state already durable).
        for student_id in graduated_ids:
            await graduation.notify_graduated_student(student_id)

        await self._emit_executed_side_effects(
            request=request,
            exclusion=exclusion,
            enrollments=enrollments,
            target_grade_id=None,
            promoted_count=0,
            held_back_count=held_back_count,
            skip_student_lecture_notifs=True,
        )

        logger.info(
            "promotion_executed_graduation_cascade",
            request_id=request.id,
            graduated_count=graduated_count,
            held_back_count=held_back_count,
            skipped_deactivated=skipped_deactivated,
        )
        return {
            "status": request.status.value,
            "promoted_count": 0,
            "held_back_count": held_back_count,
            "skipped_deactivated": skipped_deactivated,
            "graduated_count": graduated_count,
            "target_grade_id": None,
            "idempotent": False,
        }

    async def sweep_unattended_promotions(self, *, now: datetime | None = None) -> dict[str, int]:
        """Daily beat: 30-day School Admin reminder; 60-day expire (T-255)."""
        from app.infrastructure.cache.client import get_redis

        clock = now or datetime.now(timezone.utc)
        pending = await self._requests.list_by_status(GradePromotionRequestStatus.PENDING_APPROVAL)
        reminded = 0
        expired = 0

        for request in pending:
            requested_at = request.requested_at
            if requested_at.tzinfo is None:
                requested_at = requested_at.replace(tzinfo=timezone.utc)
            age_days = (clock - requested_at).total_seconds() / 86400.0

            if age_days >= PROMOTION_EXPIRE_DAYS:
                request.status = GradePromotionRequestStatus.EXPIRED
                await self._requests.update(request)
                await self._notify_promotion_expired(request)
                expired += 1
                continue

            if age_days >= PROMOTION_REMINDER_DAYS:
                redis = get_redis()
                key = f"promotion:sla_reminder30:{request.id}"
                claimed = await redis.set(key, "1", nx=True, ex=_REMINDER_REDIS_TTL_SECONDS)
                if claimed:
                    await self._notify_promotion_reminder(request)
                    reminded += 1

        if expired:
            await self._session.commit()
        logger.info(
            "promotion_unattended_sweep",
            reminded=reminded,
            expired=expired,
            pending_scanned=len(pending),
        )
        return {"reminded": reminded, "expired": expired}

    async def _notify_promotion_reminder(self, request: GradePromotionRequest) -> None:
        from app.infrastructure.notifications.account import notify_account_event

        admins = [
            u
            for u in await self._users.list_by_school_and_role(
                request.school_id, UserRole.SCHOOL_ADMIN
            )
            if u.status == UserAccountStatus.ACTIVE
        ]
        for admin in admins:
            await notify_account_event(
                session=self._session,
                template_key="account.promotion_approval_reminder",
                recipient_user_id=admin.authentik_id,
                school_id=request.school_id,
                params={"request_id": request.id},
            )

    async def _notify_promotion_expired(self, request: GradePromotionRequest) -> None:
        from app.infrastructure.notifications.account import notify_account_event

        initiator = await self._users.get_by_id(request.initiated_by_user_id)
        if initiator is None:
            return
        await notify_account_event(
            session=self._session,
            template_key="account.promotion_expired",
            recipient_user_id=initiator.authentik_id,
            school_id=request.school_id,
            params={"request_id": request.id},
        )

    async def mark_terminal_failure(
        self, *, school_id: str, promotion_request_id: str, reason: str
    ) -> None:
        """Persist ``failed`` after Celery retries are exhausted; notify Platform Admins."""
        request = await self._requests.get_by_id(promotion_request_id)
        if request is None or request.school_id != school_id:
            return
        if request.status == GradePromotionRequestStatus.EXECUTED:
            return

        request.status = GradePromotionRequestStatus.FAILED
        request.failure_reason = reason[:2000]
        await self._requests.update(request)
        await self._session.commit()

        from app.infrastructure.audit.log import audit
        from app.infrastructure.events.promotion import publish_promotion_event
        from app.infrastructure.notifications.account import notify_account_event
        from app.infrastructure.notifications.system import notify_all_platform_admins

        await audit(
            session=self._session,
            action="promotion.failed",
            actor_id="system",
            actor_role="system",
            target_type="grade_promotion_request",
            target_id=request.id,
            school_id=school_id,
            metadata={"flagged": True, "reason": reason[:200]},
        )
        await notify_all_platform_admins(
            self._session,
            template_key="system.promotion_execution_failed",
            metadata={"request_id": request.id, "school_id": school_id},
            params={
                "request_id": request.id,
                "school_id": school_id,
                "reason": reason[:200],
            },
        )
        initiator = await self._users.get_by_id(request.initiated_by_user_id)
        if initiator is not None:
            await notify_account_event(
                session=self._session,
                template_key="account.promotion_execution_failed",
                recipient_user_id=initiator.authentik_id,
                school_id=school_id,
                params={"request_id": request.id, "reason": reason[:200]},
            )
        await publish_promotion_event(
            event_type="promotion.failed",
            payload={"request_id": request.id, "school_id": school_id},
        )
        await self._session.commit()
        logger.error(
            "promotion_execution_terminal_failure",
            request_id=request.id,
            school_id=school_id,
            reason=reason,
        )

    async def _emit_executed_side_effects(
        self,
        *,
        request: GradePromotionRequest,
        exclusion: set[str],
        enrollments: list[StudentEnrollment],
        target_grade_id: str | None,
        promoted_count: int,
        held_back_count: int,
        skip_student_lecture_notifs: bool = False,
    ) -> None:
        from app.infrastructure.audit.log import audit
        from app.infrastructure.events.promotion import publish_promotion_event
        from app.infrastructure.notifications.lectures import notify_lecture_event

        await audit(
            session=self._session,
            action="promotion.executed",
            actor_id="system",
            actor_role="system",
            target_type="grade_promotion_request",
            target_id=request.id,
            school_id=request.school_id,
            metadata={
                "promoted_count": promoted_count,
                "held_back_count": held_back_count,
                "target_grade_id": target_grade_id,
            },
        )
        await publish_promotion_event(
            event_type="promotion.executed",
            payload={
                "request_id": request.id,
                "school_id": request.school_id,
                "promoted_count": promoted_count,
                "held_back_count": held_back_count,
            },
        )
        if skip_student_lecture_notifs:
            return
        for enrollment in enrollments:
            student = await self._users.get_by_id(enrollment.student_user_id)
            if student is None or student.status == UserAccountStatus.DEACTIVATED:
                continue
            held = enrollment.student_user_id in exclusion
            await notify_lecture_event(
                session=self._session,
                template_key="lectures.held_back" if held else "lectures.promoted",
                recipient_user_id=student.authentik_id,
                school_id=request.school_id,
            )

    async def _ensure_grade(
        self,
        *,
        school_id: str,
        name: str,
        academic_session: str,
        level_ordinal: int,
        promoted_from_grade_id: str | None,
    ) -> Grade:
        existing = await self._grades.get_by_name_session(school_id, name, academic_session)
        if existing is not None:
            if promoted_from_grade_id is not None and existing.promoted_from_grade_id is None:
                existing.promoted_from_grade_id = promoted_from_grade_id
                await self._session.flush()
            return existing
        grade = Grade(
            school_id=school_id,
            name=name,
            academic_session=academic_session,
            level_ordinal=level_ordinal,
            promoted_from_grade_id=promoted_from_grade_id,
            status=GradeStatus.ACTIVE,
        )
        return await self._grades.add_flush(grade)

    async def _ensure_default_section(self, grade_id: str) -> Section:
        sections = await self._sections.list_by_grade(grade_id)
        for section in sections:
            if section.is_default_internal:
                return section
        if sections:
            return sections[0]
        return await self._sections.add_flush(
            Section(
                grade_id=grade_id,
                name=DEFAULT_INTERNAL_NAME,
                is_default_internal=True,
                status=SectionStatus.ACTIVE,
            )
        )
