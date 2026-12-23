"""T-262 — launch in-app notifications for tier create / deprecate."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.api.v1.router import router as v1_router
from app.core.dependencies import get_current_user, get_db
from app.core.exceptions import setup_exception_handlers
from app.features.subscriptions.models import SubscriptionTier, TierStatus
from app.features.subscriptions.tests.test_subscription_api import _FakeTierRepo, _FakeUserRepo
from app.infrastructure.notifications.templates.system import SYSTEM_TEMPLATES, TEMPLATE_CHANNELS


def test_launch_templates_are_system_in_app_only() -> None:
    for key in (
        "system.subscription_tier_created",
        "system.subscription_tier_deprecated",
    ):
        assert key in SYSTEM_TEMPLATES
        assert TEMPLATE_CHANNELS[key] == frozenset({"in_app"})
        locales = SYSTEM_TEMPLATES[key]["default"]
        assert set(locales) == {"en", "ur", "sd", "ps"}
    assert "account.subscription_activated" not in SYSTEM_TEMPLATES


@pytest.fixture
def notify_mock(monkeypatch: pytest.MonkeyPatch) -> AsyncMock:
    mock = AsyncMock()
    monkeypatch.setattr("app.features.subscriptions.service.audit", AsyncMock())
    monkeypatch.setattr("app.features.subscriptions.service.notify_all_platform_admins", mock)
    return mock


@pytest.fixture
async def admin_client(
    monkeypatch: pytest.MonkeyPatch, notify_mock: AsyncMock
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


@pytest.mark.asyncio
async def test_create_notifies_platform_admins(
    admin_client: AsyncClient, notify_mock: AsyncMock
) -> None:
    resp = await admin_client.post(
        "/api/v1/admin/subscription-tiers/",
        json={
            "name": "School Basic",
            "slug": "school-basic-n",
            "applies_to": "school",
            "pricing_monthly_pkr": 1000,
            "caps": {},
        },
    )
    assert resp.status_code == 201, resp.text
    notify_mock.assert_awaited()
    created_call = notify_mock.await_args
    assert created_call is not None
    assert created_call.kwargs["template_key"] == "system.subscription_tier_created"
    assert created_call.kwargs["params"]["tier_name"] == "School Basic"


@pytest.mark.asyncio
async def test_deprecate_notifies_platform_admins(
    admin_client: AsyncClient, notify_mock: AsyncMock
) -> None:
    row = SubscriptionTier(
        id="tier-n1",
        name="Keep Me",
        slug="keep-me-n",
        applies_to="school",
        pricing_monthly_pkr=0,
        caps={},
        is_active=True,
        currency="PKR",
        status=TierStatus.PUBLISHED,
    )
    row.created_at = datetime.now(timezone.utc)
    _FakeTierRepo.store[row.id] = row

    resp = await admin_client.post("/api/v1/admin/subscription-tiers/tier-n1/deprecate")
    assert resp.status_code == 200, resp.text
    deprecated_call = notify_mock.await_args
    assert deprecated_call is not None
    assert deprecated_call.kwargs["template_key"] == "system.subscription_tier_deprecated"


@pytest.mark.asyncio
async def test_failed_validation_does_not_notify(
    admin_client: AsyncClient, notify_mock: AsyncMock
) -> None:
    resp = await admin_client.post(
        "/api/v1/admin/subscription-tiers/",
        json={
            "name": "Too Big",
            "slug": "too-big-n",
            "applies_to": "school",
            "pricing_monthly_pkr": 0,
            "caps": {"blob": "x" * (16 * 1024)},
        },
    )
    assert resp.status_code == 422, resp.text
    notify_mock.assert_not_awaited()
