"""T-263 — scoped published-tier list + own subscription state."""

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
from app.features.subscriptions.models import (
    SubscriberType,
    Subscription,
    SubscriptionStatus,
    SubscriptionTier,
    TierStatus,
)


def _tier(*, id: str, applies_to: str, published: bool = True) -> SubscriptionTier:
    row = SubscriptionTier(
        id=id,
        name=id,
        slug=id,
        applies_to=applies_to,
        pricing_monthly_pkr=1000,
        caps={},
        is_active=published,
        currency="PKR",
        status=TierStatus.PUBLISHED if published else TierStatus.DEPRECATED,
    )
    row.created_at = datetime.now(timezone.utc)
    return row


class _FakeRepo:
    tiers: dict[str, SubscriptionTier] = {}
    subscriptions: list[Subscription] = []
    school_districts: dict[str, str] = {}

    def __init__(self, session: Any) -> None:
        pass

    async def list_tiers(self) -> list[SubscriptionTier]:
        return [t for t in self.tiers.values() if t.deleted_at is None]

    async def list_published_for_scope(
        self, applies_to: SubscriberType | str
    ) -> list[SubscriptionTier]:
        return [
            t
            for t in self.tiers.values()
            if str(t.applies_to) == str(applies_to)
            and t.is_active
            and t.status == TierStatus.PUBLISHED
            and t.deleted_at is None
        ]

    async def get_subscription_for(
        self, subscriber_type: SubscriberType | str, subscriber_id: str
    ) -> Subscription | None:
        for row in self.subscriptions:
            if (
                str(row.subscriber_type) == str(subscriber_type)
                and row.subscriber_id == subscriber_id
            ):
                return row
        return None

    async def count_subscriptions(self) -> int:
        return len(self.subscriptions)

    async def get_district_id_for_school(self, school_id: str) -> str | None:
        return self.school_districts.get(school_id)


def _app_for(claims: dict[str, object]) -> FastAPI:
    app = FastAPI()
    setup_exception_handlers(app)
    app.include_router(v1_router, prefix="/api/v1")

    async def _override_user() -> dict[str, object]:
        return claims

    async def _override_db() -> AsyncGenerator[AsyncMock, None]:
        yield AsyncMock()

    app.dependency_overrides[get_current_user] = _override_user
    app.dependency_overrides[get_db] = _override_db
    return app


@pytest.fixture
def seeded(monkeypatch: pytest.MonkeyPatch) -> None:
    _FakeRepo.tiers = {
        "d1": _tier(id="d1", applies_to="district"),
        "s1": _tier(id="s1", applies_to="school"),
        "s-dep": _tier(id="s-dep", applies_to="school", published=False),
    }
    _FakeRepo.subscriptions = []
    _FakeRepo.school_districts = {"sch-1": "dist-1"}
    monkeypatch.setattr("app.features.subscriptions.service.SubscriptionRepository", _FakeRepo)


async def _client(claims: dict[str, object]) -> AsyncClient:
    transport = ASGITransport(app=_app_for(claims))
    return AsyncClient(transport=transport, base_url="http://test")


@pytest.mark.asyncio
async def test_district_admin_sees_only_district_published_tiers(seeded: None) -> None:
    async with await _client(
        {"sub": "da-1", "role": "district_admin", "district_id": "dist-1", "tenant_type": "school"}
    ) as ac:
        resp = await ac.get("/api/v1/subscription-tiers")
    assert resp.status_code == 200, resp.text
    ids = {row["id"] for row in resp.json()["data"]}
    assert ids == {"d1"}


@pytest.mark.asyncio
async def test_school_admin_sees_only_school_published_tiers(seeded: None) -> None:
    async with await _client(
        {"sub": "sa-1", "role": "school_admin", "school_id": "sch-1", "tenant_type": "school"}
    ) as ac:
        resp = await ac.get("/api/v1/subscription-tiers")
    assert resp.status_code == 200, resp.text
    ids = {row["id"] for row in resp.json()["data"]}
    assert ids == {"s1"}


@pytest.mark.asyncio
async def test_teacher_cannot_list_scoped_tiers(seeded: None) -> None:
    async with await _client(
        {"sub": "t-1", "role": "teacher", "school_id": "sch-1", "tenant_type": "school"}
    ) as ac:
        resp = await ac.get("/api/v1/subscription-tiers")
    assert resp.status_code == 403, resp.text


@pytest.mark.asyncio
async def test_own_state_is_no_subscription(seeded: None) -> None:
    async with await _client(
        {"sub": "sa-1", "role": "school_admin", "school_id": "sch-1", "tenant_type": "school"}
    ) as ac:
        resp = await ac.get("/api/v1/subscriptions/me")
    assert resp.status_code == 200, resp.text
    assert resp.json()["data"]["status"] == "no_subscription"
    assert resp.json()["data"]["upgrade_allowed"] is True
    assert _FakeRepo.subscriptions == []


@pytest.mark.asyncio
async def test_coordinator_can_read_school_state(seeded: None) -> None:
    async with await _client(
        {"sub": "c-1", "role": "coordinator", "school_id": "sch-1", "tenant_type": "school"}
    ) as ac:
        resp = await ac.get("/api/v1/subscriptions/me")
    assert resp.status_code == 200, resp.text
    assert resp.json()["data"]["status"] == "no_subscription"


@pytest.mark.asyncio
async def test_district_admin_cannot_use_platform_crud(seeded: None) -> None:
    async with await _client(
        {"sub": "da-1", "role": "district_admin", "district_id": "dist-1", "tenant_type": "school"}
    ) as ac:
        resp = await ac.post(
            "/api/v1/admin/subscription-tiers/",
            json={
                "name": "Nope",
                "slug": "nope",
                "applies_to": "district",
                "pricing_monthly_pkr": 0,
                "caps": {},
            },
        )
    assert resp.status_code == 403, resp.text


@pytest.mark.asyncio
async def test_independent_caller_gets_404(seeded: None) -> None:
    async with await _client(
        {
            "sub": "ind-1",
            "role": "independent_teacher",
            "tenant_type": "independent",
        }
    ) as ac:
        resp = await ac.get("/api/v1/subscription-tiers")
    assert resp.status_code == 404, resp.text


def _district_subscription() -> Subscription:
    row = Subscription(
        id="sub-dist-1",
        tier_id="d1",
        subscriber_type=SubscriberType.DISTRICT,
        subscriber_id="dist-1",
        district_id="dist-1",
        status=SubscriptionStatus.ACTIVE,
    )
    return row


@pytest.mark.asyncio
async def test_school_upgrade_allowed_when_district_has_no_subscription(seeded: None) -> None:
    async with await _client(
        {
            "sub": "sa-1",
            "role": "school_admin",
            "school_id": "sch-1",
            "district_id": "dist-1",
            "tenant_type": "school",
        }
    ) as ac:
        state = await ac.get("/api/v1/subscriptions/me")
        upgrade = await ac.post("/api/v1/subscriptions/upgrade")
    assert state.status_code == 200, state.text
    assert state.json()["data"]["upgrade_allowed"] is True
    assert state.json()["data"]["inherited_from_district"] is False
    assert upgrade.status_code == 200, upgrade.text
    assert upgrade.json()["data"]["coming_soon"] is True
    assert _FakeRepo.subscriptions == []


@pytest.mark.asyncio
async def test_district_subscription_hides_and_blocks_school_upgrade(seeded: None) -> None:
    _FakeRepo.subscriptions = [_district_subscription()]
    async with await _client(
        {
            "sub": "sa-1",
            "role": "school_admin",
            "school_id": "sch-1",
            "district_id": "dist-1",
            "tenant_type": "school",
        }
    ) as ac:
        state = await ac.get("/api/v1/subscriptions/me")
        upgrade = await ac.post("/api/v1/subscriptions/upgrade")
    assert state.status_code == 200, state.text
    assert state.json()["data"]["upgrade_allowed"] is False
    assert state.json()["data"]["inherited_from_district"] is True
    assert upgrade.status_code == 412, upgrade.text
    assert upgrade.json()["error"]["code"] == "PRECONDITION_FAILED"
    assert "district already has a subscription" in upgrade.json()["error"]["message"]
    assert len(_FakeRepo.subscriptions) == 1


@pytest.mark.asyncio
async def test_other_district_subscription_does_not_affect_school(seeded: None) -> None:
    """§3.13: a school must not inherit another district's subscription row."""
    other = Subscription(
        id="sub-dist-2",
        tier_id="d1",
        subscriber_type=SubscriberType.DISTRICT,
        subscriber_id="dist-2",
        district_id="dist-2",
        status=SubscriptionStatus.ACTIVE,
    )
    _FakeRepo.subscriptions = [other]
    async with await _client(
        {
            "sub": "sa-1",
            "role": "school_admin",
            "school_id": "sch-1",
            "district_id": "dist-1",
            "tenant_type": "school",
        }
    ) as ac:
        state = await ac.get("/api/v1/subscriptions/me")
        upgrade = await ac.post("/api/v1/subscriptions/upgrade")
    assert state.status_code == 200, state.text
    assert state.json()["data"]["subscriber_id"] == "sch-1"
    assert state.json()["data"]["upgrade_allowed"] is True
    assert state.json()["data"]["inherited_from_district"] is False
    assert upgrade.status_code == 200, upgrade.text
    assert upgrade.json()["data"]["coming_soon"] is True
    assert len(_FakeRepo.subscriptions) == 1


@pytest.mark.asyncio
async def test_school_admin_state_is_scoped_to_own_school(seeded: None) -> None:
    """§3.13: /subscriptions/me returns only the caller's school, never another school's id."""
    async with await _client(
        {
            "sub": "sa-2",
            "role": "school_admin",
            "school_id": "sch-2",
            "district_id": "dist-2",
            "tenant_type": "school",
        }
    ) as ac:
        resp = await ac.get("/api/v1/subscriptions/me")
    assert resp.status_code == 200, resp.text
    assert resp.json()["data"]["subscriber_id"] == "sch-2"
    assert resp.json()["data"]["subscriber_id"] != "sch-1"
