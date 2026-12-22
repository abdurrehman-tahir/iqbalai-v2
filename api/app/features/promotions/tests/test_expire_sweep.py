"""T-255 — promotion expire / 30-day reminder sweep."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import pytest

from app.features.promotions.models import GradePromotionRequest, GradePromotionRequestStatus
from app.features.promotions.service import PromotionService
from app.features.users.models import User, UserAccountStatus, UserRole
from app.tasks.beat_schedule import BEAT_SCHEDULE


class _FakePromotionRepo:
    def __init__(self, session: Any) -> None:
        self._session = session

    async def list_by_status(
        self, status: GradePromotionRequestStatus
    ) -> list[GradePromotionRequest]:
        return [r for r in self._session.requests.values() if r.status == status]

    async def update(self, request: GradePromotionRequest) -> GradePromotionRequest:
        self._session.requests[request.id] = request
        return request


class _FakeUserRepo:
    def __init__(self, session: Any) -> None:
        self._session = session

    async def get_by_id(self, user_id: str) -> User | None:
        user: User | None = self._session.users.get(user_id)
        return user

    async def list_by_school_and_role(self, school_id: str, role: UserRole) -> list[User]:
        return [
            u for u in self._session.users.values() if u.school_id == school_id and u.role == role
        ]


class _MemSession:
    def __init__(self) -> None:
        self.requests: dict[str, GradePromotionRequest] = {}
        self.users: dict[str, User] = {}
        self.committed = 0

    async def commit(self) -> None:
        self.committed += 1


@pytest.fixture
def mem(monkeypatch: pytest.MonkeyPatch) -> _MemSession:
    session = _MemSession()
    monkeypatch.setattr(
        "app.features.promotions.service.GradePromotionRequestRepository",
        _FakePromotionRepo,
    )
    monkeypatch.setattr("app.features.promotions.service.UserRepository", _FakeUserRepo)
    monkeypatch.setattr(
        "app.features.promotions.service.GradeRepository", lambda _s: SimpleNamespace()
    )
    monkeypatch.setattr(
        "app.features.promotions.service.StudentEnrollmentRepository",
        lambda _s: SimpleNamespace(),
    )
    monkeypatch.setattr(
        "app.features.promotions.service.SectionRepository", lambda _s: SimpleNamespace()
    )
    return session


def _pending(age_days: int, request_id: str = "req-1") -> GradePromotionRequest:
    now = datetime.now(timezone.utc)
    return GradePromotionRequest(
        id=request_id,
        school_id="school-1",
        initiating_grade_id="grade-9",
        initiated_by_user_id="coord-1",
        exclusion_list=[],
        status=GradePromotionRequestStatus.PENDING_APPROVAL,
        requested_at=now - timedelta(days=age_days),
    )


@pytest.mark.asyncio
async def test_thirty_day_reminder_invoked(
    mem: _MemSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    mem.requests["req-1"] = _pending(30)
    mem.users["admin-1"] = User(
        id="admin-1",
        authentik_id="admin-1",
        email="admin@test.com",
        display_name="Admin",
        role=UserRole.SCHOOL_ADMIN,
        status=UserAccountStatus.ACTIVE,
        school_id="school-1",
    )
    mem.users["coord-1"] = User(
        id="coord-1",
        authentik_id="coord-1",
        email="coord@test.com",
        display_name="Coord",
        role=UserRole.COORDINATOR,
        status=UserAccountStatus.ACTIVE,
        school_id="school-1",
    )

    redis = AsyncMock()
    redis.set = AsyncMock(return_value=True)
    monkeypatch.setattr("app.infrastructure.cache.client.get_redis", lambda: redis)
    reminder = AsyncMock()
    expired = AsyncMock()
    monkeypatch.setattr(PromotionService, "_notify_promotion_reminder", reminder)
    monkeypatch.setattr(PromotionService, "_notify_promotion_expired", expired)

    svc = PromotionService(mem)  # type: ignore[arg-type]
    result = await svc.sweep_unattended_promotions()

    assert result == {"reminded": 1, "expired": 0}
    reminder.assert_awaited_once()
    expired.assert_not_awaited()
    assert mem.requests["req-1"].status == GradePromotionRequestStatus.PENDING_APPROVAL


@pytest.mark.asyncio
async def test_sixty_day_marks_expired(mem: _MemSession, monkeypatch: pytest.MonkeyPatch) -> None:
    mem.requests["req-1"] = _pending(60)
    mem.users["coord-1"] = User(
        id="coord-1",
        authentik_id="coord-1",
        email="coord@test.com",
        display_name="Coord",
        role=UserRole.COORDINATOR,
        status=UserAccountStatus.ACTIVE,
        school_id="school-1",
    )

    expired_notify = AsyncMock()
    monkeypatch.setattr(PromotionService, "_notify_promotion_expired", expired_notify)
    monkeypatch.setattr(PromotionService, "_notify_promotion_reminder", AsyncMock())

    svc = PromotionService(mem)  # type: ignore[arg-type]
    result = await svc.sweep_unattended_promotions()

    assert result == {"reminded": 0, "expired": 1}
    assert mem.requests["req-1"].status == GradePromotionRequestStatus.EXPIRED
    assert mem.committed == 1
    expired_notify.assert_awaited_once()


def test_beat_schedule_registers_expire_unattended() -> None:
    entry = BEAT_SCHEDULE["expire-unattended-promotions"]
    assert entry["task"] == "promotion.expire_unattended"  # type: ignore[index]
