"""API contract tests for Platform Admin tier deprecate + validation — T-261."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from datetime import datetime, timezone
from typing import Any
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.api.v1.router import router as v1_router
from app.core.dependencies import get_current_user, get_db
from app.core.exceptions import setup_exception_handlers
from app.features.subscriptions.models import SubscriberType, SubscriptionTier, TierStatus


def _tier(
    *,
    id: str,
    slug: str,
    applies_to: str = "school",
    is_active: bool = True,
) -> SubscriptionTier:
    row = SubscriptionTier(
        id=id,
        name=slug,
        slug=slug,
        applies_to=applies_to,
        pricing_monthly_pkr=1000,
        caps={},
        is_active=is_active,
        currency="PKR",
        status=TierStatus.PUBLISHED if is_active else TierStatus.DEPRECATED,
    )
    row.created_at = datetime.now(timezone.utc)
    row.updated_at = datetime.now(timezone.utc)
    return row


class _FakeTierRepo:
    store: dict[str, SubscriptionTier] = {}

    def __init__(self, session: Any) -> None:
        pass

    async def list_tiers(self) -> list[SubscriptionTier]:
        return [t for t in self.store.values() if t.deleted_at is None]

    async def get_tier_by_id(self, id: str) -> SubscriptionTier | None:
        return self.store.get(id)

    async def get_tier_by_slug(self, slug: str) -> SubscriptionTier | None:
        for tier in self.store.values():
            if tier.slug == slug:
                return tier
        return None

    async def count_by_applies_to(self, applies_to: SubscriberType | str) -> int:
        return sum(
            1
            for tier in self.store.values()
            if str(tier.applies_to) == str(applies_to) and tier.deleted_at is None
        )

    async def create_tier(self, tier: SubscriptionTier) -> SubscriptionTier:
        if getattr(tier, "created_at", None) is None:
            tier.created_at = datetime.now(timezone.utc)
        self.store[tier.id] = tier
        return tier

    async def update_tier(self, tier: SubscriptionTier) -> SubscriptionTier:
        self.store[tier.id] = tier
        return tier


class _FakeUserRepo:
    def __init__(self, session: Any) -> None:
        pass

    async def get_by_authentik_id(self, authentik_id: str) -> None:
        return None

    async def get_by_id(self, user_id: str) -> None:
        return None


@pytest.fixture
def audit_mock(monkeypatch: pytest.MonkeyPatch) -> AsyncMock:
    mock = AsyncMock()
    monkeypatch.setattr("app.features.subscriptions.service.audit", mock)
    monkeypatch.setattr(
        "app.features.subscriptions.service.notify_all_platform_admins", AsyncMock()
    )
    return mock


@pytest.fixture
async def admin_client(
    monkeypatch: pytest.MonkeyPatch, audit_mock: AsyncMock
) -> AsyncGenerator[AsyncClient, None]:
    _FakeTierRepo.store = {}
    monkeypatch.setattr("app.features.subscriptions.service.SubscriptionRepository", _FakeTierRepo)
    monkeypatch.setattr("app.features.subscriptions.service.UserRepository", _FakeUserRepo)

    app = FastAPI()
    setup_exception_handlers(app)
    app.include_router(v1_router, prefix="/api/v1")

    async def _override_user() -> dict[str, object]:
        return {"sub": "admin-1", "role": "platform_admin"}

    async def _override_db() -> AsyncGenerator[AsyncMock, None]:
        yield AsyncMock()

    app.dependency_overrides[get_current_user] = _override_user
    app.dependency_overrides[get_db] = _override_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
async def teacher_client(
    monkeypatch: pytest.MonkeyPatch, audit_mock: AsyncMock
) -> AsyncGenerator[AsyncClient, None]:
    _FakeTierRepo.store = {}
    monkeypatch.setattr("app.features.subscriptions.service.SubscriptionRepository", _FakeTierRepo)
    monkeypatch.setattr("app.features.subscriptions.service.UserRepository", _FakeUserRepo)

    app = FastAPI()
    setup_exception_handlers(app)
    app.include_router(v1_router, prefix="/api/v1")

    async def _override_user() -> dict[str, object]:
        return {"sub": "teacher-1", "role": "teacher"}

    async def _override_db() -> AsyncGenerator[AsyncMock, None]:
        yield AsyncMock()

    app.dependency_overrides[get_current_user] = _override_user
    app.dependency_overrides[get_db] = _override_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_create_edit_deprecate_happy_path(
    admin_client: AsyncClient, audit_mock: AsyncMock
) -> None:
    created = await admin_client.post(
        "/api/v1/admin/subscription-tiers/",
        json={
            "name": "School Basic",
            "slug": "school-basic",
            "applies_to": "school",
            "pricing_monthly_pkr": 5000,
            "caps": {"max_students": 200},
        },
    )
    assert created.status_code == 201, created.text
    tier_id = created.json()["data"]["id"]
    assert created.json()["data"]["is_active"] is True

    updated = await admin_client.put(
        f"/api/v1/admin/subscription-tiers/{tier_id}",
        json={"name": "School Basic Plus", "pricing_monthly_pkr": 6000},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["data"]["name"] == "School Basic Plus"

    deprecated = await admin_client.post(f"/api/v1/admin/subscription-tiers/{tier_id}/deprecate")
    assert deprecated.status_code == 200, deprecated.text
    body = deprecated.json()["data"]
    assert body["is_active"] is False
    assert body["id"] == tier_id

    listed = await admin_client.get("/api/v1/admin/subscription-tiers/")
    assert listed.status_code == 200
    assert any(row["id"] == tier_id for row in listed.json()["data"])

    actions = [call.kwargs["action"] for call in audit_mock.await_args_list]
    assert "subscription_tier.created" in actions
    assert "subscription_tier.updated" in actions
    assert "subscription_tier.deprecated" in actions


@pytest.mark.asyncio
async def test_invalid_caps_rejected(admin_client: AsyncClient) -> None:
    oversized = {"blob": "x" * (16 * 1024)}
    resp = await admin_client.post(
        "/api/v1/admin/subscription-tiers/",
        json={
            "name": "Too Big",
            "slug": "too-big",
            "applies_to": "school",
            "pricing_monthly_pkr": 0,
            "caps": oversized,
        },
    )
    assert resp.status_code == 422, resp.text
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.asyncio
async def test_eleventh_tier_in_same_scope_rejected(admin_client: AsyncClient) -> None:
    for i in range(10):
        _FakeTierRepo.store[f"tier-{i}"] = _tier(id=f"tier-{i}", slug=f"school-{i}")
    resp = await admin_client.post(
        "/api/v1/admin/subscription-tiers/",
        json={
            "name": "Eleventh",
            "slug": "school-eleventh",
            "applies_to": "school",
            "pricing_monthly_pkr": 0,
            "caps": {},
        },
    )
    assert resp.status_code == 422, resp.text
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.asyncio
async def test_non_admin_cannot_create_tier(teacher_client: AsyncClient) -> None:
    resp = await teacher_client.post(
        "/api/v1/admin/subscription-tiers/",
        json={
            "name": "Nope",
            "slug": "nope",
            "applies_to": "school",
            "pricing_monthly_pkr": 0,
            "caps": {},
        },
    )
    assert resp.status_code == 403, resp.text


@pytest.mark.asyncio
async def test_delete_deprecates_without_removing_row(admin_client: AsyncClient) -> None:
    _FakeTierRepo.store["tier-keep"] = _tier(id="tier-keep", slug="keep-me")
    resp = await admin_client.delete("/api/v1/admin/subscription-tiers/tier-keep")
    assert resp.status_code == 200, resp.text
    kept = _FakeTierRepo.store["tier-keep"]
    assert kept.deleted_at is None
    assert kept.is_active is False
    assert kept.status == TierStatus.DEPRECATED
