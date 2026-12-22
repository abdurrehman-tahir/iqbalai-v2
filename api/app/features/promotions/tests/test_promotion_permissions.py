"""T-258: school-tenant-only + §6.19 initiate/approve role matrix (union-derived)."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.api.v1.router import router as v1_router
from app.core.dependencies import ROLE_HIERARCHY, get_current_user, get_db
from app.core.exceptions import setup_exception_handlers
from app.features.grades.models import Grade, GradeStatus
from app.features.promotions.models import GradePromotionRequest, GradePromotionRequestStatus
from app.features.promotions.tests.test_promotion_api import (
    _FakeEnrollmentRepo,
    _FakeGradeRepo,
    _FakePromotionRepo,
    _FakeUserRepo,
    _stub_promotion_side_effects,
)
from app.features.users.models import User, UserAccountStatus, UserRole

# Single source of truth for role coverage — never hand-list a subset (Rule 14 / §6.19).
ALL_ROLES = tuple(sorted(ROLE_HIERARCHY.keys()))

# Flow 2 §4 + ARCH §6.19: initiate min=coordinator; approve min=school_admin.
CAN_INITIATE = frozenset(
    role for role, level in ROLE_HIERARCHY.items() if level >= ROLE_HIERARCHY["coordinator"]
)
CAN_APPROVE = frozenset(
    role for role, level in ROLE_HIERARCHY.items() if level >= ROLE_HIERARCHY["school_admin"]
)


def _grade() -> Grade:
    return Grade(
        id="grade-9",
        school_id="school-1",
        name="Grade 9",
        academic_session="2025-2026",
        status=GradeStatus.ACTIVE,
    )


def _user_for_role(role: str, *, authentik_id: str) -> User:
    # Map JWT role string → UserRole enum when it exists on the school tenant.
    try:
        user_role = UserRole(role)
    except ValueError:
        # independent_* never persist as school User rows for these endpoints.
        user_role = UserRole.TEACHER
    return User(
        id=authentik_id,
        authentik_id=authentik_id,
        email=f"{authentik_id}@test.com",
        display_name=role,
        role=user_role,
        status=UserAccountStatus.ACTIVE,
        school_id="school-1",
        # Coordinators need scoped_ids covering the initiating grade (Flow 2 scope).
        scoped_ids="Grade 9,Grade 10" if user_role == UserRole.COORDINATOR else None,
    )


async def _client_as(
    monkeypatch: pytest.MonkeyPatch,
    claims: dict[str, object],
) -> AsyncGenerator[AsyncClient, None]:
    _stub_promotion_side_effects(monkeypatch)
    _FakeGradeRepo.store = {"grade-9": _grade()}
    actor_id = str(claims["sub"])
    role = str(claims["role"])
    _FakeUserRepo.users = {actor_id: _user_for_role(role, authentik_id=actor_id)}
    _FakeEnrollmentRepo.rows = []
    pending = GradePromotionRequest(
        id="req-pending",
        school_id="school-1",
        initiating_grade_id="grade-9",
        initiated_by_user_id="coord-seed",
        exclusion_list=[],
        status=GradePromotionRequestStatus.PENDING_APPROVAL,
        requested_at=datetime.now(timezone.utc),
    )
    pending.created_at = datetime.now(timezone.utc)
    pending.updated_at = datetime.now(timezone.utc)
    _FakePromotionRepo.store = {pending.id: pending}

    monkeypatch.setattr("app.features.promotions.service.GradeRepository", _FakeGradeRepo)
    monkeypatch.setattr("app.features.promotions.service.UserRepository", _FakeUserRepo)
    monkeypatch.setattr(
        "app.features.promotions.service.StudentEnrollmentRepository", _FakeEnrollmentRepo
    )
    monkeypatch.setattr(
        "app.features.promotions.service.GradePromotionRequestRepository", _FakePromotionRepo
    )

    class _FakeTask:
        @staticmethod
        def delay(**kwargs: str) -> None:
            return None

    monkeypatch.setattr("app.features.promotions.tasks.execute_promotion", _FakeTask)

    app = FastAPI()
    setup_exception_handlers(app)
    app.include_router(v1_router, prefix="/api/v1")

    async def _override_user() -> dict[str, object]:
        return claims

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
@pytest.mark.parametrize(
    "role",
    ["independent_teacher", "independent_student"],
)
async def test_independent_promotion_endpoints_404(
    monkeypatch: pytest.MonkeyPatch, role: str
) -> None:
    claims: dict[str, object] = {
        "sub": f"indie-{role}",
        "role": role,
        "tenant_type": "independent",
    }
    async for client in _client_as(monkeypatch, claims):
        roster = await client.get("/api/v1/grades/grade-9/promotion-roster")
        create = await client.post(
            "/api/v1/grades/grade-9/promotion-requests",
            json={"initiating_grade_id": "grade-9", "exclusion_list": []},
        )
        listed = await client.get("/api/v1/promotion-requests")
        approve = await client.post("/api/v1/promotion-requests/req-pending/approve")
        grad_coord = await client.get("/api/v1/graduation/requests")
        grad_admin = await client.get("/api/v1/school/admin/graduation/requests")
        assert roster.status_code == 404, roster.text
        assert create.status_code == 404, create.text
        assert listed.status_code == 404, listed.text
        assert approve.status_code == 404, approve.text
        assert grad_coord.status_code == 404, grad_coord.text
        assert grad_admin.status_code == 404, grad_admin.text


@pytest.mark.asyncio
@pytest.mark.parametrize("role", ALL_ROLES)
async def test_initiate_role_matrix_exhaustive(monkeypatch: pytest.MonkeyPatch, role: str) -> None:
    """Every ROLE_HIERARCHY member: initiate allowed iff level >= coordinator."""
    if role.startswith("independent_"):
        pytest.skip("independent covered by dedicated 404 test")
    claims: dict[str, object] = {
        "sub": f"actor-{role}",
        "role": role,
        "tenant_type": "school",
        "school_id": "school-1",
    }
    async for client in _client_as(monkeypatch, claims):
        resp = await client.post(
            "/api/v1/grades/grade-9/promotion-requests",
            json={"initiating_grade_id": "grade-9", "exclusion_list": []},
        )
        if role in CAN_INITIATE:
            # May 201 or 409 if seed pending collides — both prove auth passed.
            assert resp.status_code in (201, 409), (role, resp.status_code, resp.text)
        else:
            assert resp.status_code == 403, (role, resp.status_code, resp.text)


@pytest.mark.asyncio
@pytest.mark.parametrize("role", ALL_ROLES)
async def test_approve_role_matrix_exhaustive(monkeypatch: pytest.MonkeyPatch, role: str) -> None:
    """Coordinator cannot approve; school_admin+ can (district/platform inherit)."""
    if role.startswith("independent_"):
        pytest.skip("independent covered by dedicated 404 test")
    claims: dict[str, object] = {
        "sub": f"actor-{role}",
        "role": role,
        "tenant_type": "school",
        "school_id": "school-1",
    }
    async for client in _client_as(monkeypatch, claims):
        resp = await client.post("/api/v1/promotion-requests/req-pending/approve")
        if role in CAN_APPROVE:
            assert resp.status_code == 200, (role, resp.status_code, resp.text)
        else:
            assert resp.status_code == 403, (role, resp.status_code, resp.text)


def test_matrix_expectations_derived_from_hierarchy() -> None:
    assert "coordinator" in CAN_INITIATE
    assert "school_admin" in CAN_INITIATE
    assert "coordinator" not in CAN_APPROVE
    assert "school_admin" in CAN_APPROVE
    assert "district_admin" in CAN_APPROVE
    assert "platform_admin" in CAN_APPROVE
    assert set(ALL_ROLES) == set(ROLE_HIERARCHY)
