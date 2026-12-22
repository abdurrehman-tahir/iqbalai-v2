"""T-257 — promotion audit + NATS + lecture notifs on execute."""

from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import pytest

from app.features.promotions.models import GradePromotionRequest, GradePromotionRequestStatus
from app.features.promotions.service import PromotionService
from app.features.users.models import User, UserAccountStatus, UserRole


@pytest.mark.asyncio
async def test_approve_emits_audit_and_nats(monkeypatch: pytest.MonkeyPatch) -> None:
    session = AsyncMock()
    session.commit = AsyncMock()

    admin = User(
        id="admin-1",
        authentik_id="admin-1",
        email="a@t.com",
        display_name="Admin",
        role=UserRole.SCHOOL_ADMIN,
        status=UserAccountStatus.ACTIVE,
        school_id="school-1",
    )
    coord = User(
        id="coord-1",
        authentik_id="coord-1",
        email="c@t.com",
        display_name="Coord",
        role=UserRole.COORDINATOR,
        status=UserAccountStatus.ACTIVE,
        school_id="school-1",
    )
    req = GradePromotionRequest(
        id="req-1",
        school_id="school-1",
        initiating_grade_id="grade-9",
        initiated_by_user_id="coord-1",
        exclusion_list=[],
        status=GradePromotionRequestStatus.PENDING_APPROVAL,
        requested_at=datetime.now(timezone.utc),
    )

    class _ReqRepo:
        def __init__(self, _s: Any) -> None:
            pass

        async def get_by_id(self, _id: str) -> GradePromotionRequest:
            return req

        async def update(self, r: GradePromotionRequest) -> GradePromotionRequest:
            return r

    class _UserRepo:
        def __init__(self, _s: Any) -> None:
            pass

        async def get_by_authentik_id(self, aid: str) -> User | None:
            return admin if aid == "admin-1" else coord if aid == "coord-1" else None

        async def get_by_id(self, uid: str) -> User | None:
            return coord if uid == "coord-1" else admin if uid == "admin-1" else None

    monkeypatch.setattr("app.features.promotions.service.GradePromotionRequestRepository", _ReqRepo)
    monkeypatch.setattr("app.features.promotions.service.UserRepository", _UserRepo)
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

    audit = AsyncMock()
    publish = AsyncMock()
    notify = AsyncMock()
    monkeypatch.setattr("app.infrastructure.audit.log.audit", audit)
    monkeypatch.setattr("app.infrastructure.events.promotion.publish_promotion_event", publish)
    monkeypatch.setattr("app.infrastructure.notifications.account.notify_account_event", notify)
    monkeypatch.setattr(
        "app.features.promotions.tasks.execute_promotion",
        SimpleNamespace(delay=lambda **_k: None),
    )

    svc = PromotionService(session)
    result = await svc.approve_request("req-1", {}, actor_id="admin-1")
    assert result.status == GradePromotionRequestStatus.APPROVED
    audit.assert_awaited()
    assert audit.await_args is not None
    assert audit.await_args.kwargs["action"] == "promotion.approved"
    publish.assert_awaited()
    assert publish.await_args is not None
    assert publish.await_args.kwargs["event_type"] == "promotion.approved"
    notify.assert_awaited()


@pytest.mark.asyncio
async def test_execute_notifies_promoted_and_held_back(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.features.promotions.tests.test_execute_promotion import (
        _FakeEnrollmentRepo,
        _FakeGradeRepo,
        _FakePromotionRepo,
        _FakeSectionRepo,
        _FakeUserRepo,
        _MemSession,
        _seed_grade9_request,
    )

    mem = _MemSession()
    _seed_grade9_request(mem, exclusion=["stu-2"])
    monkeypatch.setattr("app.features.promotions.service.GradeRepository", _FakeGradeRepo)
    monkeypatch.setattr("app.features.promotions.service.SectionRepository", _FakeSectionRepo)
    monkeypatch.setattr(
        "app.features.promotions.service.StudentEnrollmentRepository", _FakeEnrollmentRepo
    )
    monkeypatch.setattr("app.features.promotions.service.UserRepository", _FakeUserRepo)
    monkeypatch.setattr(
        "app.features.promotions.service.GradePromotionRequestRepository",
        _FakePromotionRepo,
    )
    monkeypatch.setattr(
        "app.features.promotions.service.get_settings",
        lambda: SimpleNamespace(FINAL_GRADE_LEVEL_ORDINAL=12),
    )

    lecture_notify = AsyncMock()
    audit = AsyncMock()
    publish = AsyncMock()
    monkeypatch.setattr(
        "app.infrastructure.notifications.lectures.notify_lecture_event", lecture_notify
    )
    monkeypatch.setattr("app.infrastructure.audit.log.audit", audit)
    monkeypatch.setattr("app.infrastructure.events.promotion.publish_promotion_event", publish)

    svc = PromotionService(mem)  # type: ignore[arg-type]
    await svc.execute_approved(school_id="school-1", promotion_request_id="req-1")

    keys = [c.kwargs["template_key"] for c in lecture_notify.await_args_list]
    assert "lectures.promoted" in keys
    assert "lectures.held_back" in keys
    assert publish.await_args is not None
    assert publish.await_args.kwargs["event_type"] == "promotion.executed"
    assert audit.await_args is not None
    assert audit.await_args.kwargs["action"] == "promotion.executed"
