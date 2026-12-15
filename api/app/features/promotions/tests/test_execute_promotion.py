"""T-253 — atomic promotion execute (non-final grades)."""

from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import pytest

# AsyncMock imported for T-257 side-effect stubs in mem fixture.

from app.features.grades.models import Grade, GradeStatus
from app.features.promotions.models import GradePromotionRequest, GradePromotionRequestStatus
from app.features.promotions.service import PromotionService
from app.features.promotions.session_labels import next_academic_session, next_grade_name
from app.features.sections.models import Section, SectionStatus
from app.features.student_enrollments.models import StudentEnrollment, StudentEnrollmentStatus
from app.features.users.models import User, UserAccountStatus, UserRole


def test_next_academic_session_increments() -> None:
    assert next_academic_session("2025-2026") == "2026-2027"


def test_next_grade_name_replaces_ordinal() -> None:
    assert next_grade_name("Grade 9", 10) == "Grade 10"


class _FakeGradeRepo:
    def __init__(self, session: Any) -> None:
        self._session = session

    async def get_by_id(self, id: str) -> Grade | None:
        grade: Grade | None = self._session.grades.get(id)
        return grade

    async def get_by_name_session(
        self, school_id: str, name: str, academic_session: str
    ) -> Grade | None:
        for grade in self._session.grades.values():
            if (
                grade.school_id == school_id
                and grade.name == name
                and grade.academic_session == academic_session
            ):
                found: Grade = grade
                return found
        return None

    async def add_flush(self, grade: Grade) -> Grade:
        self._session.grades[grade.id] = grade
        self._session.flushed.append(("grade", grade.id))
        return grade


class _FakeSectionRepo:
    def __init__(self, session: Any) -> None:
        self._session = session

    async def list_by_grade(self, grade_id: str, include_archived: bool = False) -> list[Section]:
        return [s for s in self._session.sections.values() if s.grade_id == grade_id]

    async def add_flush(self, section: Section) -> Section:
        self._session.sections[section.id] = section
        self._session.flushed.append(("section", section.id))
        return section


class _FakeEnrollmentRepo:
    def __init__(self, session: Any) -> None:
        self._session = session

    async def list_active_for_grade(
        self, grade_id: str, academic_session: str
    ) -> list[StudentEnrollment]:
        return [
            e
            for e in self._session.enrollments
            if e.grade_id == grade_id
            and e.academic_session == academic_session
            and e.status == StudentEnrollmentStatus.ACTIVE
        ]

    async def get_active_by_student_session(
        self, student_user_id: str, academic_session: str
    ) -> StudentEnrollment | None:
        for e in self._session.enrollments:
            if (
                e.student_user_id == student_user_id
                and e.academic_session == academic_session
                and e.status == StudentEnrollmentStatus.ACTIVE
            ):
                found: StudentEnrollment = e
                return found
        return None

    async def add_flush(self, enrollment: StudentEnrollment) -> StudentEnrollment:
        self._session.enrollments.append(enrollment)
        self._session.flushed.append(("enrollment", enrollment.student_user_id))
        return enrollment


class _FakeUserRepo:
    def __init__(self, session: Any) -> None:
        self._session = session

    async def get_by_id(self, user_id: str) -> User | None:
        user: User | None = self._session.users.get(user_id)
        return user


class _FakePromotionRepo:
    def __init__(self, session: Any) -> None:
        self._session = session

    async def get_by_id(self, request_id: str) -> GradePromotionRequest | None:
        request: GradePromotionRequest | None = self._session.requests.get(request_id)
        return request

    async def update(self, request: GradePromotionRequest) -> GradePromotionRequest:
        self._session.requests[request.id] = request
        return request


class _MemSession:
    def __init__(self) -> None:
        self.grades: dict[str, Grade] = {}
        self.sections: dict[str, Section] = {}
        self.enrollments: list[StudentEnrollment] = []
        self.users: dict[str, User] = {}
        self.requests: dict[str, GradePromotionRequest] = {}
        self.flushed: list[tuple[str, str]] = []
        self.committed = 0

    async def flush(self) -> None:
        return None

    async def commit(self) -> None:
        self.committed += 1


def _student(user_id: str, *, status: UserAccountStatus = UserAccountStatus.ACTIVE) -> User:
    return User(
        id=user_id,
        authentik_id=user_id,
        email=f"{user_id}@test.com",
        display_name=user_id,
        role=UserRole.STUDENT,
        status=status,
        school_id="school-1",
    )


@pytest.fixture
def mem(monkeypatch: pytest.MonkeyPatch) -> _MemSession:
    session = _MemSession()
    monkeypatch.setattr("app.features.promotions.service.GradeRepository", _FakeGradeRepo)
    monkeypatch.setattr("app.features.promotions.service.SectionRepository", _FakeSectionRepo)
    monkeypatch.setattr(
        "app.features.promotions.service.StudentEnrollmentRepository", _FakeEnrollmentRepo
    )
    monkeypatch.setattr("app.features.promotions.service.UserRepository", _FakeUserRepo)
    monkeypatch.setattr(
        "app.features.promotions.service.GradePromotionRequestRepository", _FakePromotionRepo
    )
    monkeypatch.setattr(
        "app.features.promotions.service.get_settings",
        lambda: SimpleNamespace(FINAL_GRADE_LEVEL_ORDINAL=12),
    )
    # T-257 side effects — stub so unit execute tests stay DB-free.
    monkeypatch.setattr("app.infrastructure.audit.log.audit", AsyncMock())
    monkeypatch.setattr(
        "app.infrastructure.events.promotion.publish_promotion_event", AsyncMock()
    )
    monkeypatch.setattr(
        "app.infrastructure.notifications.lectures.notify_lecture_event", AsyncMock()
    )
    monkeypatch.setattr(
        "app.infrastructure.notifications.account.notify_account_event", AsyncMock()
    )
    monkeypatch.setattr(
        "app.infrastructure.notifications.system.notify_all_platform_admins", AsyncMock()
    )
    return session


def _seed_grade9_request(session: _MemSession, *, exclusion: list[str]) -> GradePromotionRequest:
    grade9 = Grade(
        id="grade-9",
        school_id="school-1",
        name="Grade 9",
        academic_session="2025-2026",
        level_ordinal=9,
        status=GradeStatus.ACTIVE,
    )
    session.grades[grade9.id] = grade9
    session.sections["sec-a"] = Section(
        id="sec-a",
        grade_id="grade-9",
        name="A",
        is_default_internal=False,
        status=SectionStatus.ACTIVE,
    )
    for sid, status in (("stu-1", UserAccountStatus.ACTIVE), ("stu-2", UserAccountStatus.ACTIVE)):
        session.users[sid] = _student(sid, status=status)
        session.enrollments.append(
            StudentEnrollment(
                id=f"en-{sid}",
                school_id="school-1",
                student_user_id=sid,
                grade_id="grade-9",
                section_id="sec-a",
                academic_session="2025-2026",
                status=StudentEnrollmentStatus.ACTIVE,
                enrolled_at=datetime.now(timezone.utc),
            )
        )
    req = GradePromotionRequest(
        id="req-1",
        school_id="school-1",
        initiating_grade_id="grade-9",
        initiated_by_user_id="coord-1",
        exclusion_list=exclusion,
        status=GradePromotionRequestStatus.APPROVED,
        requested_at=datetime.now(timezone.utc),
        approved_at=datetime.now(timezone.utc),
        approved_by_user_id="admin-1",
    )
    session.requests[req.id] = req
    return req


@pytest.mark.asyncio
async def test_execute_promotes_and_holds_back(mem: _MemSession) -> None:
    _seed_grade9_request(mem, exclusion=["stu-2"])
    svc = PromotionService(mem)  # type: ignore[arg-type]
    result = await svc.execute_approved(school_id="school-1", promotion_request_id="req-1")

    assert result["status"] == "executed"
    assert result["promoted_count"] == 1
    assert result["held_back_count"] == 1

    req = mem.requests["req-1"]
    assert req.status == GradePromotionRequestStatus.EXECUTED
    assert req.target_grade_id is not None

    target = mem.grades[req.target_grade_id]
    assert target.name == "Grade 10"
    assert target.academic_session == "2026-2027"
    assert target.promoted_from_grade_id == "grade-9"
    assert target.level_ordinal == 10

    held_grades = [
        g for g in mem.grades.values() if g.name == "Grade 9" and g.academic_session == "2026-2027"
    ]
    assert len(held_grades) == 1

    new_enrollments = [e for e in mem.enrollments if e.academic_session == "2026-2027"]
    by_student = {e.student_user_id: e for e in new_enrollments}
    assert by_student["stu-1"].grade_id == target.id
    assert by_student["stu-2"].grade_id == held_grades[0].id
    assert mem.committed == 1


@pytest.mark.asyncio
async def test_execute_skips_deactivated(mem: _MemSession) -> None:
    _seed_grade9_request(mem, exclusion=[])
    mem.users["stu-2"].status = UserAccountStatus.DEACTIVATED

    svc = PromotionService(mem)  # type: ignore[arg-type]
    result = await svc.execute_approved(school_id="school-1", promotion_request_id="req-1")

    assert result["promoted_count"] == 1
    assert result["skipped_deactivated"] == 1
    new_ids = {e.student_user_id for e in mem.enrollments if e.academic_session == "2026-2027"}
    assert new_ids == {"stu-1"}


@pytest.mark.asyncio
async def test_execute_rollback_on_forced_failure(mem: _MemSession) -> None:
    _seed_grade9_request(mem, exclusion=[])
    svc = PromotionService(mem)  # type: ignore[arg-type]

    # Fail during enrollment flush to simulate mid-transaction error before commit.
    original_add = svc._enrollments.add_flush

    async def _failing_add(enrollment: StudentEnrollment) -> StudentEnrollment:
        await original_add(enrollment)
        raise RuntimeError("forced mid-task failure")

    svc._enrollments.add_flush = _failing_add  # type: ignore[method-assign]

    with pytest.raises(RuntimeError, match="forced mid-task failure"):
        await svc.execute_approved(school_id="school-1", promotion_request_id="req-1")

    assert mem.committed == 0
    # Status stays EXECUTING in-memory (would roll back with a real DB transaction).
    assert mem.requests["req-1"].status == GradePromotionRequestStatus.EXECUTING


@pytest.mark.asyncio
async def test_mark_terminal_failure_notifies_platform_admins(
    mem: _MemSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    _seed_grade9_request(mem, exclusion=[])
    mem.requests["req-1"].status = GradePromotionRequestStatus.EXECUTING

    notify = AsyncMock()
    monkeypatch.setattr(
        "app.infrastructure.notifications.system.notify_all_platform_admins",
        notify,
    )

    svc = PromotionService(mem)  # type: ignore[arg-type]
    await svc.mark_terminal_failure(
        school_id="school-1",
        promotion_request_id="req-1",
        reason="boom",
    )

    assert mem.requests["req-1"].status == GradePromotionRequestStatus.FAILED
    assert mem.requests["req-1"].failure_reason == "boom"
    notify.assert_awaited_once()
    assert notify.await_args is not None
    assert notify.await_args.kwargs["template_key"] == "system.promotion_execution_failed"


def test_retry_or_fail_marks_failed_when_retries_exhausted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.features.promotions import tasks as promo_tasks

    calls = {"failed": 0}

    async def _mark(_session: object, **_kwargs: object) -> None:
        calls["failed"] += 1

    monkeypatch.setattr(promo_tasks, "_mark_failed", _mark)
    monkeypatch.setattr(
        promo_tasks, "run_db", lambda builder: __import__("asyncio").run(builder(None))
    )

    class _Task:
        max_retries = 5
        request = SimpleNamespace(retries=5)

        def retry(self, exc: BaseException) -> None:
            raise AssertionError("should not retry when exhausted")

    promo_tasks._retry_or_fail(
        _Task(),
        "school-1",
        "req-1",
        RuntimeError("db blew up"),
    )
    assert calls["failed"] == 1


def test_retry_or_fail_raises_retry_when_attempts_remain() -> None:
    from app.features.promotions import tasks as promo_tasks

    class _RetrySignal(Exception):
        pass

    class _Task:
        max_retries = 5
        request = SimpleNamespace(retries=2)

        def retry(self, exc: BaseException) -> None:
            raise _RetrySignal(str(exc))

    with pytest.raises(_RetrySignal):
        promo_tasks._retry_or_fail(
            _Task(),
            "school-1",
            "req-1",
            RuntimeError("transient"),
        )
