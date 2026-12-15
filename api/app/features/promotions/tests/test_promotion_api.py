"""API contract tests for promotion initiate — T-251."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from datetime import datetime, timezone
from typing import Any
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient


def _stub_promotion_side_effects(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.infrastructure.audit.log.audit", AsyncMock())
    monkeypatch.setattr(
        "app.infrastructure.events.promotion.publish_promotion_event", AsyncMock()
    )
    monkeypatch.setattr(
        "app.infrastructure.notifications.account.notify_account_event", AsyncMock()
    )

from app.api.v1.router import router as v1_router
from app.core.dependencies import get_current_user, get_db
from app.core.exceptions import setup_exception_handlers
from app.features.grades.models import Grade, GradeStatus
from app.features.promotions.models import GradePromotionRequest, GradePromotionRequestStatus
from app.features.student_enrollments.models import StudentEnrollment, StudentEnrollmentStatus
from app.features.users.models import User, UserAccountStatus, UserRole


class _FakeGradeRepo:
    store: dict[str, Grade] = {}

    def __init__(self, session: Any) -> None:
        pass

    async def get_by_id(self, id: str) -> Grade | None:
        return self.store.get(id)


class _FakeUserRepo:
    users: dict[str, User] = {}

    def __init__(self, session: Any) -> None:
        pass

    async def get_by_authentik_id(self, authentik_id: str) -> User | None:
        return self.users.get(authentik_id)

    async def get_by_id(self, user_id: str) -> User | None:
        for user in self.users.values():
            if user.id == user_id:
                return user
        return None

    async def list_by_school_and_role(self, school_id: str, role: UserRole) -> list[User]:
        return [
            u
            for u in self.users.values()
            if u.school_id == school_id and u.role == role
        ]


class _FakeEnrollmentRepo:
    rows: list[StudentEnrollment] = []

    def __init__(self, session: Any) -> None:
        pass

    async def list_active_for_grade(
        self, grade_id: str, academic_session: str
    ) -> list[StudentEnrollment]:
        return [
            r
            for r in self.rows
            if r.grade_id == grade_id
            and r.academic_session == academic_session
            and r.status == StudentEnrollmentStatus.ACTIVE
        ]


class _FakePromotionRepo:
    store: dict[str, GradePromotionRequest] = {}

    def __init__(self, session: Any) -> None:
        pass

    async def get_by_id(self, request_id: str) -> GradePromotionRequest | None:
        return self.store.get(request_id)

    async def get_pending_for_grade(self, initiating_grade_id: str) -> GradePromotionRequest | None:
        return next(
            (
                r
                for r in self.store.values()
                if r.initiating_grade_id == initiating_grade_id
                and r.status == GradePromotionRequestStatus.PENDING_APPROVAL
                and r.deleted_at is None
            ),
            None,
        )

    async def list_for_school(
        self,
        school_id: str,
        *,
        status: GradePromotionRequestStatus | None = None,
    ) -> list[GradePromotionRequest]:
        rows = [r for r in self.store.values() if r.school_id == school_id and r.deleted_at is None]
        if status is not None:
            rows = [r for r in rows if r.status == status]
        return rows

    async def create(self, request: GradePromotionRequest) -> GradePromotionRequest:
        now = datetime.now(timezone.utc)
        request.created_at = now
        request.updated_at = now
        self.store[request.id] = request
        return request

    async def update(self, request: GradePromotionRequest) -> GradePromotionRequest:
        self.store[request.id] = request
        return request


def _coordinator(scope: str = "Grade 9,Grade 10") -> User:
    return User(
        id="coord-1",
        authentik_id="coord-1",
        email="coord@test.com",
        display_name="Coord",
        role=UserRole.COORDINATOR,
        status=UserAccountStatus.ACTIVE,
        school_id="school-1",
        scoped_ids=scope,
    )


def _student(uid: str, name: str) -> User:
    return User(
        id=uid,
        authentik_id=uid,
        email=f"{uid}@test.com",
        display_name=name,
        role=UserRole.STUDENT,
        status=UserAccountStatus.ACTIVE,
        school_id="school-1",
    )


def _grade() -> Grade:
    return Grade(
        id="grade-9",
        school_id="school-1",
        name="Grade 9",
        academic_session="2025-2026",
        level_ordinal=9,
        status=GradeStatus.ACTIVE,
    )


@pytest.fixture
async def client(monkeypatch: pytest.MonkeyPatch) -> AsyncGenerator[AsyncClient, None]:
    _stub_promotion_side_effects(monkeypatch)
    _FakeGradeRepo.store = {"grade-9": _grade()}
    _FakeUserRepo.users = {
        "coord-1": _coordinator(),
        "stu-1": _student("stu-1", "Alice"),
        "stu-2": _student("stu-2", "Bob"),
        "stu-3": _student("stu-3", "Cara"),
    }
    _FakeEnrollmentRepo.rows = [
        StudentEnrollment(
            id="en-1",
            school_id="school-1",
            student_user_id="stu-1",
            grade_id="grade-9",
            section_id="sec-a",
            academic_session="2025-2026",
            status=StudentEnrollmentStatus.ACTIVE,
            enrolled_at=datetime.now(timezone.utc),
        ),
        StudentEnrollment(
            id="en-2",
            school_id="school-1",
            student_user_id="stu-2",
            grade_id="grade-9",
            section_id="sec-a",
            academic_session="2025-2026",
            status=StudentEnrollmentStatus.ACTIVE,
            enrolled_at=datetime.now(timezone.utc),
        ),
        StudentEnrollment(
            id="en-3",
            school_id="school-1",
            student_user_id="stu-3",
            grade_id="grade-9",
            section_id="sec-a",
            academic_session="2025-2026",
            status=StudentEnrollmentStatus.ACTIVE,
            enrolled_at=datetime.now(timezone.utc),
        ),
    ]
    _FakePromotionRepo.store = {}

    monkeypatch.setattr("app.features.promotions.service.GradeRepository", _FakeGradeRepo)
    monkeypatch.setattr("app.features.promotions.service.UserRepository", _FakeUserRepo)
    monkeypatch.setattr(
        "app.features.promotions.service.StudentEnrollmentRepository", _FakeEnrollmentRepo
    )
    monkeypatch.setattr(
        "app.features.promotions.service.GradePromotionRequestRepository", _FakePromotionRepo
    )

    app = FastAPI()
    setup_exception_handlers(app)
    app.include_router(v1_router, prefix="/api/v1")

    async def _override_user() -> dict[str, object]:
        return {"sub": "coord-1", "role": "coordinator", "school_id": "school-1"}

    async def _override_db() -> AsyncGenerator[AsyncMock, None]:
        session = AsyncMock()
        session.commit = AsyncMock()
        yield session

    app.dependency_overrides[get_current_user] = _override_user
    app.dependency_overrides[get_db] = _override_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_create_promotion_with_exclusion_list(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/v1/grades/grade-9/promotion-requests",
        json={
            "initiating_grade_id": "grade-9",
            "exclusion_list": ["stu-1", "stu-2"],
        },
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()["data"]
    assert data["status"] == "pending_approval"
    assert data["exclusion_list"] == ["stu-1", "stu-2"]
    assert data["initiating_grade_id"] == "grade-9"


@pytest.mark.asyncio
async def test_second_pending_for_same_grade_conflicts(client: AsyncClient) -> None:
    first = await client.post(
        "/api/v1/grades/grade-9/promotion-requests",
        json={"initiating_grade_id": "grade-9", "exclusion_list": []},
    )
    assert first.status_code == 201
    second = await client.post(
        "/api/v1/grades/grade-9/promotion-requests",
        json={"initiating_grade_id": "grade-9", "exclusion_list": ["stu-1"]},
    )
    assert second.status_code == 409


@pytest.mark.asyncio
async def test_out_of_scope_grade_forbidden(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _FakeUserRepo.users["coord-1"] = _coordinator(scope="Grade 11")
    resp = await client.post(
        "/api/v1/grades/grade-9/promotion-requests",
        json={"initiating_grade_id": "grade-9", "exclusion_list": []},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_roster_lists_active_students(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/grades/grade-9/promotion-roster")
    assert resp.status_code == 200, resp.text
    rows = resp.json()["data"]
    assert {r["student_user_id"] for r in rows} == {"stu-1", "stu-2", "stu-3"}


@pytest.mark.asyncio
async def test_get_promotion_request(client: AsyncClient) -> None:
    created = await client.post(
        "/api/v1/grades/grade-9/promotion-requests",
        json={"initiating_grade_id": "grade-9", "exclusion_list": ["stu-3"]},
    )
    request_id = created.json()["data"]["id"]
    resp = await client.get(f"/api/v1/promotion-requests/{request_id}")
    assert resp.status_code == 200
    assert resp.json()["data"]["exclusion_list"] == ["stu-3"]


@pytest.fixture
async def admin_client(monkeypatch: pytest.MonkeyPatch) -> AsyncGenerator[AsyncClient, None]:
    _stub_promotion_side_effects(monkeypatch)
    _FakeGradeRepo.store = {"grade-9": _grade()}
    admin = User(
        id="admin-1",
        authentik_id="admin-1",
        email="admin@test.com",
        display_name="Admin",
        role=UserRole.SCHOOL_ADMIN,
        status=UserAccountStatus.ACTIVE,
        school_id="school-1",
    )
    _FakeUserRepo.users = {
        "admin-1": admin,
        "coord-1": _coordinator(),
        "stu-1": _student("stu-1", "Alice"),
    }
    _FakeEnrollmentRepo.rows = [
        StudentEnrollment(
            id="en-1",
            school_id="school-1",
            student_user_id="stu-1",
            grade_id="grade-9",
            section_id="sec-a",
            academic_session="2025-2026",
            status=StudentEnrollmentStatus.ACTIVE,
            enrolled_at=datetime.now(timezone.utc),
        )
    ]
    _FakePromotionRepo.store = {}

    monkeypatch.setattr("app.features.promotions.service.GradeRepository", _FakeGradeRepo)
    monkeypatch.setattr("app.features.promotions.service.UserRepository", _FakeUserRepo)
    monkeypatch.setattr(
        "app.features.promotions.service.StudentEnrollmentRepository", _FakeEnrollmentRepo
    )
    monkeypatch.setattr(
        "app.features.promotions.service.GradePromotionRequestRepository", _FakePromotionRepo
    )

    # Seed a pending request as coordinator would.
    pending = GradePromotionRequest(
        id="req-pending",
        school_id="school-1",
        initiating_grade_id="grade-9",
        initiated_by_user_id="coord-1",
        exclusion_list=["stu-1"],
        status=GradePromotionRequestStatus.PENDING_APPROVAL,
        requested_at=datetime.now(timezone.utc),
    )
    pending.created_at = datetime.now(timezone.utc)
    pending.updated_at = datetime.now(timezone.utc)
    _FakePromotionRepo.store[pending.id] = pending

    app = FastAPI()
    setup_exception_handlers(app)
    app.include_router(v1_router, prefix="/api/v1")

    async def _override_user() -> dict[str, object]:
        return {"sub": "admin-1", "role": "school_admin", "school_id": "school-1"}

    async def _override_db() -> AsyncGenerator[AsyncMock, None]:
        session = AsyncMock()
        session.commit = AsyncMock()
        yield session

    app.dependency_overrides[get_current_user] = _override_user
    app.dependency_overrides[get_db] = _override_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_admin_lists_and_approves(
    admin_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    delay_calls: list[dict[str, str]] = []

    class _FakeTask:
        @staticmethod
        def delay(**kwargs: str) -> None:
            delay_calls.append(kwargs)

    monkeypatch.setattr(
        "app.features.promotions.tasks.execute_promotion",
        _FakeTask,
    )

    listed = await admin_client.get("/api/v1/promotion-requests?status=pending_approval")
    assert listed.status_code == 200
    assert len(listed.json()["data"]) == 1

    approved = await admin_client.post("/api/v1/promotion-requests/req-pending/approve")
    assert approved.status_code == 200
    assert approved.json()["data"]["status"] == "approved"
    assert delay_calls == [{"school_id": "school-1", "promotion_request_id": "req-pending"}]


@pytest.mark.asyncio
async def test_admin_rejects_with_reason(admin_client: AsyncClient) -> None:
    rejected = await admin_client.post(
        "/api/v1/promotion-requests/req-pending/reject",
        json={"reason": "Hold for midterms"},
    )
    assert rejected.status_code == 200
    data = rejected.json()["data"]
    assert data["status"] == "rejected"
    assert data["rejection_reason"] == "Hold for midterms"
