"""T-269 — persist self-study / independent student questions."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.api.v1.router import router as v1_router
from app.core.dependencies import get_current_user, get_db
from app.core.exceptions import setup_exception_handlers
from app.db.base import Base
from app.features.independent_users.models import (
    IndependentUser,
    IndependentUserAccountStatus,
    IndependentUserRole,
)
from app.features.self_study.questions import (
    IndependentSelfStudyQuestion,
    SchoolSelfStudyQuestion,
    SelfStudyQuestionMode,
)
from app.features.self_study.sessions import (
    IndependentSelfStudySession,
    SchoolSelfStudySession,
    SelfStudySessionStatus,
)
from app.features.users.models import User, UserAccountStatus, UserRole

_ROOT = Path(__file__).resolve().parents[4]
_SCHOOL_MIG = _ROOT / "alembic" / "versions" / "school" / "0091_self_study_questions.py"
_IND_MIG = _ROOT / "alembic" / "versions" / "independent" / "0028_self_study_questions.py"

SCHOOL_STUDENT = User(
    id="school-u1",
    authentik_id="auth-school-1",
    email="s@example.com",
    display_name="School Student",
    role=UserRole.STUDENT,
    status=UserAccountStatus.ACTIVE,
    school_id="school-1",
)
IND_STUDENT = IndependentUser(
    id="ind-u1",
    authentik_id="auth-ind-1",
    email="i@example.com",
    display_name="Ind Student",
    role=IndependentUserRole.INDEPENDENT_STUDENT,
    status=IndependentUserAccountStatus.ACTIVE,
)
SCHOOL_SESSION = SchoolSelfStudySession(
    id="sess-school-1",
    student_user_id=SCHOOL_STUDENT.id,
    started_at=datetime.now(timezone.utc),
    material_id="mat-1",
)
IND_SESSION = IndependentSelfStudySession(
    id="sess-ind-1",
    student_user_id=IND_STUDENT.id,
    started_at=datetime.now(timezone.utc),
    material_id="mat-ind-1",
)


def test_question_tables_both_schemas() -> None:
    assert "school.self_study_questions" in Base.metadata.tables
    assert "independent.self_study_questions" in Base.metadata.tables
    assert _SCHOOL_MIG.is_file()
    assert _IND_MIG.is_file()
    school = _SCHOOL_MIG.read_text(encoding="utf-8")
    independent = _IND_MIG.read_text(encoding="utf-8")
    assert 'revision: str = "school_0091"' in school
    assert 'down_revision: str = "school_0090"' in school
    assert 'revision: str = "independent_0028"' in independent
    assert 'down_revision: str = "independent_0027"' in independent
    assert "reference_self_study" in school
    assert "reference_self_study" in independent


def test_question_defaults_mode_reference_self_study() -> None:
    row = SchoolSelfStudyQuestion(
        student_user_id="u1",
        session_id="s1",
        question_text="What is force?",
        content_element_ref="session:s1",
        asked_at=datetime.now(timezone.utc),
    )
    assert row.mode == SelfStudyQuestionMode.REFERENCE_SELF_STUDY
    assert row.tenant_type.value == "school"


class _FakeSchoolUserRepo:
    def __init__(self, session: Any) -> None:
        pass

    async def get_by_authentik_id(self, authentik_id: str) -> User | None:
        return SCHOOL_STUDENT if authentik_id == "auth-school-1" else None


class _FakeIndUserRepo:
    def __init__(self, session: Any) -> None:
        pass

    async def get_by_authentik_id(self, authentik_id: str) -> IndependentUser | None:
        return IND_STUDENT if authentik_id == "auth-ind-1" else None


def _make_session(
    *,
    school: SchoolSelfStudySession | None,
    independent: IndependentSelfStudySession | None,
    stored: list[object],
) -> AsyncMock:
    session = AsyncMock()

    async def _get(model: object, pk: str) -> object | None:
        if model is SchoolSelfStudySession and school is not None and pk == school.id:
            return school
        if (
            model is IndependentSelfStudySession
            and independent is not None
            and pk == independent.id
        ):
            return independent
        return None

    def _add(row: object) -> None:
        stored.append(row)

    async def _refresh(row: object) -> None:
        return None

    session.get = _get
    session.add = _add
    session.commit = AsyncMock()
    session.refresh = _refresh
    return session


def _app(
    *,
    claims: dict[str, object] | None,
    session: AsyncMock,
) -> FastAPI:
    application = FastAPI()
    setup_exception_handlers(application)
    application.include_router(v1_router, prefix="/api/v1")

    async def _db() -> AsyncGenerator[AsyncMock, None]:
        yield session

    application.dependency_overrides[get_db] = _db
    if claims is not None:
        application.dependency_overrides[get_current_user] = lambda: claims
    return application


@pytest.mark.asyncio
async def test_persist_school_self_study_question(monkeypatch: pytest.MonkeyPatch) -> None:
    stored: list[object] = []
    published: list[dict[str, Any]] = []

    async def _publish(*, payload: dict[str, Any]) -> None:
        published.append(payload)

    monkeypatch.setattr(
        "app.features.self_study.session_service.UserRepository",
        _FakeSchoolUserRepo,
    )
    monkeypatch.setattr(
        "app.features.self_study.question_service.publish_self_study_question_asked",
        _publish,
    )
    monkeypatch.setattr(
        "app.features.self_study.question_service.current_teacher_share_stamp",
        AsyncMock(return_value="share"),
    )
    session = _make_session(school=SCHOOL_SESSION, independent=None, stored=stored)
    app = _app(
        claims={"sub": "auth-school-1", "role": "student", "tenant_type": "school"},
        session=session,
    )
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/self-study/me/sessions/sess-school-1/questions",
            json={"question_text": "What is Newton's first law?"},
        )
    assert resp.status_code == 200
    body = resp.json()["data"]
    assert body["mode"] == "reference_self_study"
    assert body["tenant_type"] == "school"
    assert body["session_id"] == "sess-school-1"
    assert body["material_id"] == "mat-1"
    assert body["question_text"] == "What is Newton's first law?"
    assert len(stored) == 1
    assert isinstance(stored[0], SchoolSelfStudyQuestion)
    assert stored[0].mode == SelfStudyQuestionMode.REFERENCE_SELF_STUDY
    assert published and published[0]["mode"] == "self_study"
    assert published[0]["tenant_type"] == "school"


@pytest.mark.asyncio
async def test_persist_independent_self_study_question(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stored: list[object] = []
    published: list[dict[str, Any]] = []

    async def _publish(*, payload: dict[str, Any]) -> None:
        published.append(payload)

    monkeypatch.setattr(
        "app.features.self_study.session_service.IndependentUserRepository",
        _FakeIndUserRepo,
    )
    monkeypatch.setattr(
        "app.features.self_study.question_service.publish_self_study_question_asked",
        _publish,
    )
    session = _make_session(school=None, independent=IND_SESSION, stored=stored)
    app = _app(
        claims={
            "sub": "auth-ind-1",
            "role": "independent_student",
            "tenant_type": "independent",
        },
        session=session,
    )
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/self-study/me/sessions/sess-ind-1/questions",
            json={"question_text": "Explain osmosis"},
        )
    assert resp.status_code == 200
    body = resp.json()["data"]
    assert body["mode"] == "reference_self_study"
    assert body["tenant_type"] == "independent"
    assert isinstance(stored[0], IndependentSelfStudyQuestion)
    assert published[0]["tenant_type"] == "independent"
    assert published[0]["mode"] == "self_study"


@pytest.mark.asyncio
async def test_wrong_session_returns_404(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.features.self_study.session_service.UserRepository",
        _FakeSchoolUserRepo,
    )
    session = _make_session(school=SCHOOL_SESSION, independent=None, stored=[])
    app = _app(
        claims={"sub": "auth-school-1", "role": "student", "tenant_type": "school"},
        session=session,
    )
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/self-study/me/sessions/missing-session/questions",
            json={"question_text": "Hello"},
        )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_unauthenticated_question_returns_401() -> None:
    session = _make_session(school=None, independent=None, stored=[])
    app = _app(claims=None, session=session)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/self-study/me/sessions/sess-school-1/questions",
            json={"question_text": "Hello"},
        )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_ended_session_returns_404(monkeypatch: pytest.MonkeyPatch) -> None:
    ended = SchoolSelfStudySession(
        id="sess-ended",
        student_user_id=SCHOOL_STUDENT.id,
        started_at=datetime.now(timezone.utc),
        status=SelfStudySessionStatus.ENDED,
    )
    monkeypatch.setattr(
        "app.features.self_study.session_service.UserRepository",
        _FakeSchoolUserRepo,
    )
    session = _make_session(school=ended, independent=None, stored=[])
    app = _app(
        claims={"sub": "auth-school-1", "role": "student", "tenant_type": "school"},
        session=session,
    )
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/self-study/me/sessions/sess-ended/questions",
            json={"question_text": "Hello"},
        )
    assert resp.status_code == 404
