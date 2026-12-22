"""Tests for permission dependency primitives per T-008 acceptance criteria."""

from __future__ import annotations

import pytest
from fastapi import Depends, FastAPI
from httpx import ASGITransport, AsyncClient

from app.core.dependencies import ROLE_HIERARCHY, get_current_user, require_school_tenant
from app.core.exceptions import setup_exception_handlers


def _make_claims(role: str) -> dict[str, object]:
    return {"sub": "user123", "role": role, "email": "test@school.pk"}


def test_role_hierarchy_has_nine_roles() -> None:
    assert len(ROLE_HIERARCHY) == 9


def test_platform_admin_is_highest() -> None:
    assert ROLE_HIERARCHY["platform_admin"] == 6


def test_student_and_parent_are_peers() -> None:
    assert ROLE_HIERARCHY["student"] == ROLE_HIERARCHY["parent"]


def test_independent_roles_match_school_peers() -> None:
    assert ROLE_HIERARCHY["independent_teacher"] == ROLE_HIERARCHY["teacher"]
    assert ROLE_HIERARCHY["independent_student"] == ROLE_HIERARCHY["student"]


def test_require_role_allows_higher_role() -> None:
    """Platform Admin can access teacher endpoint."""
    claims = _make_claims("platform_admin")
    # Simulate the inner check function
    required_level = ROLE_HIERARCHY.get("teacher", 0)
    caller_level = ROLE_HIERARCHY.get(str(claims["role"]), 0)
    assert caller_level >= required_level


def test_require_role_blocks_lower_role() -> None:
    """Teacher cannot access district_admin endpoint."""
    claims = _make_claims("teacher")
    required_level = ROLE_HIERARCHY.get("district_admin", 0)
    caller_level = ROLE_HIERARCHY.get(str(claims["role"]), 0)
    assert caller_level < required_level


def test_coordinator_allows_school_admin_resource() -> None:
    """require_role('coordinator') allows school_admin (higher role)."""
    caller_level = ROLE_HIERARCHY["school_admin"]
    required_level = ROLE_HIERARCHY["coordinator"]
    assert caller_level >= required_level


def test_parent_has_no_elevated_rights() -> None:
    """Parent cannot access coordinator resources."""
    assert ROLE_HIERARCHY["parent"] < ROLE_HIERARCHY["coordinator"]


@pytest.mark.asyncio
async def test_require_school_tenant_404s_independent() -> None:
    app = FastAPI()
    setup_exception_handlers(app)

    @app.get(
        "/school-only",
        dependencies=[require_school_tenant()],
        response_model=dict[str, str],
        operation_id="test_require_school_tenant_independent",
    )
    async def _ok() -> dict[str, str]:
        return {"ok": "1"}

    async def _indie() -> dict[str, object]:
        return {"sub": "i1", "role": "independent_teacher", "tenant_type": "independent"}

    app.dependency_overrides[get_current_user] = _indie
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/school-only")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_require_school_tenant_allows_school() -> None:
    app = FastAPI()
    setup_exception_handlers(app)

    @app.get(
        "/school-only",
        dependencies=[require_school_tenant()],
        response_model=dict[str, str],
        operation_id="test_require_school_tenant_school",
    )
    async def _ok(_claims: dict[str, object] = Depends(get_current_user)) -> dict[str, str]:
        return {"ok": "1"}

    async def _school() -> dict[str, object]:
        return {"sub": "s1", "role": "coordinator", "tenant_type": "school"}

    app.dependency_overrides[get_current_user] = _school
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/school-only")
    assert resp.status_code == 200
    assert resp.json() == {"ok": "1"}
