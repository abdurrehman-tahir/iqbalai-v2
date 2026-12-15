"""T-254 — final-grade promotion → graduation cascade."""

from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import pytest

# AsyncMock used for T-257 side-effect stubs.

from app.features.grades.models import Grade, GradeStatus
from app.features.promotions.models import GradePromotionRequest, GradePromotionRequestStatus
from app.features.promotions.service import PromotionService
from app.features.sections.models import Section, SectionStatus
from app.features.student_enrollments.models import StudentEnrollment, StudentEnrollmentStatus
from app.features.users.models import User, UserAccountStatus, UserRole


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
        return grade


class _FakeSectionRepo:
    def __init__(self, session: Any) -> None:
        self._session = session

    async def list_by_grade(self, grade_id: str, include_archived: bool = False) -> list[Section]:
        return [s for s in self._session.sections.values() if s.grade_id == grade_id]

    async def add_flush(self, section: Section) -> Section:
        self._session.sections[section.id] = section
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
        self.committed = 0

    async def flush(self) -> None:
        return None

    async def commit(self) -> None:
        self.committed += 1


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
    monkeypatch.setattr("app.infrastructure.audit.log.audit", AsyncMock())
    monkeypatch.setattr(
        "app.infrastructure.events.promotion.publish_promotion_event", AsyncMock()
    )
    monkeypatch.setattr(
        "app.infrastructure.notifications.lectures.notify_lecture_event", AsyncMock()
    )
    return session


def _seed_grade12(session: _MemSession, *, exclusion: list[str]) -> GradePromotionRequest:
    grade = Grade(
        id="grade-12",
        school_id="school-1",
        name="Grade 12",
        academic_session="2025-2026",
        level_ordinal=12,
        status=GradeStatus.ACTIVE,
    )
    session.grades[grade.id] = grade
    session.sections["sec-a"] = Section(
        id="sec-a",
        grade_id="grade-12",
        name="A",
        is_default_internal=False,
        status=SectionStatus.ACTIVE,
    )
    for sid in ("stu-1", "stu-2"):
        session.users[sid] = User(
            id=sid,
            authentik_id=sid,
            email=f"{sid}@test.com",
            display_name=sid,
            role=UserRole.STUDENT,
            status=UserAccountStatus.ACTIVE,
            school_id="school-1",
        )
        session.enrollments.append(
            StudentEnrollment(
                id=f"en-{sid}",
                school_id="school-1",
                student_user_id=sid,
                grade_id="grade-12",
                section_id="sec-a",
                academic_session="2025-2026",
                status=StudentEnrollmentStatus.ACTIVE,
                enrolled_at=datetime.now(timezone.utc),
            )
        )
    req = GradePromotionRequest(
        id="req-12",
        school_id="school-1",
        initiating_grade_id="grade-12",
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
async def test_final_grade_cascade_calls_graduation_per_eligible(
    mem: _MemSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    _seed_grade12(mem, exclusion=["stu-2"])

    apply_mock = AsyncMock(return_value=SimpleNamespace(id="log-1"))
    notify_mock = AsyncMock()

    class _FakeGraduation:
        def __init__(self, session: Any) -> None:
            self.apply_school_read_only_graduation = apply_mock
            self.notify_graduated_student = notify_mock

    monkeypatch.setattr(
        "app.features.graduation.service.GraduationService",
        _FakeGraduation,
    )

    svc = PromotionService(mem)  # type: ignore[arg-type]
    result = await svc.execute_approved(school_id="school-1", promotion_request_id="req-12")

    assert result["status"] == "executed"
    assert result["graduated_count"] == 1
    assert result["held_back_count"] == 1
    assert result["target_grade_id"] is None

    apply_ids = [c.args[0] for c in apply_mock.await_args_list]
    assert apply_ids == ["stu-1"]
    for call in apply_mock.await_args_list:
        assert call.kwargs["commit"] is False
        assert call.kwargs["notify"] is False

    notify_mock.assert_awaited_once_with("stu-1")

    held = [
        g for g in mem.grades.values() if g.name == "Grade 12" and g.academic_session == "2026-2027"
    ]
    assert len(held) == 1
    new_enroll = [
        e
        for e in mem.enrollments
        if e.student_user_id == "stu-2" and e.academic_session == "2026-2027"
    ]
    assert len(new_enroll) == 1
    assert mem.requests["req-12"].failure_reason == "graduation_cohort:1"


@pytest.mark.asyncio
async def test_final_grade_never_graduates_excluded(
    mem: _MemSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    _seed_grade12(mem, exclusion=["stu-1", "stu-2"])
    apply_mock = AsyncMock()
    notify_mock = AsyncMock()

    class _FakeGraduation:
        def __init__(self, session: Any) -> None:
            self.apply_school_read_only_graduation = apply_mock
            self.notify_graduated_student = notify_mock

    monkeypatch.setattr(
        "app.features.graduation.service.GraduationService",
        _FakeGraduation,
    )

    svc = PromotionService(mem)  # type: ignore[arg-type]
    result = await svc.execute_approved(school_id="school-1", promotion_request_id="req-12")

    assert result["graduated_count"] == 0
    assert result["held_back_count"] == 2
    apply_mock.assert_not_awaited()
    notify_mock.assert_not_awaited()
