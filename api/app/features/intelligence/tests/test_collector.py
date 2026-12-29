"""T-270 — collect lecture + self-study questions into the intelligence store."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock

import pytest

from app.features.intelligence.collector import collect_from_envelope
from app.features.intelligence.models import (
    CollectionMode,
    CollectionTeacherShare,
    IndependentCollectedQuestion,
    SchoolCollectedQuestion,
)


class _Store:
    def __init__(self) -> None:
        self.rows: list[object] = []

    def add(self, row: object) -> None:
        self.rows.append(row)


def _session(store: _Store) -> AsyncMock:
    session = AsyncMock()

    async def _scalar(stmt: object) -> object | None:
        compiled = str(stmt)
        tenant_independent = "independent.collected_questions" in compiled
        for row in store.rows:
            if tenant_independent and isinstance(row, IndependentCollectedQuestion):
                return row
            if not tenant_independent and isinstance(row, SchoolCollectedQuestion):
                return row
        return None

    session.scalar = _scalar
    session.add = store.add
    session.flush = AsyncMock()
    return session


def _lecture_envelope(
    *,
    tenant_type: str = "school",
    teacher_share: str = "share",
    question_id: str = "lq-1",
) -> dict[str, Any]:
    return {
        "event_type": "student.question.asked",
        "tenant_type": tenant_type,
        "user_id": "stu-1",
        "lecture_id": "lec-1",
        "payload": {
            "question_id": question_id,
            "student_user_id": "stu-1",
            "question_text": "Why does ice float?",
            "paragraph_id": "p-9",
            "teacher_share": teacher_share,
            "tenant_type": tenant_type,
        },
    }


def _self_study_envelope(*, tenant_type: str = "independent") -> dict[str, Any]:
    return {
        "event_type": "student.qa.asked",
        "tenant_type": tenant_type,
        "user_id": "ind-1" if tenant_type == "independent" else "stu-1",
        "session_id": "sess-1",
        "payload": {
            "question_id": "ssq-1",
            "student_user_id": "ind-1" if tenant_type == "independent" else "stu-1",
            "question_text": "Explain osmosis",
            "content_element_ref": "material:mat-1",
            "mode": "self_study",
            "collection_mode": "reference_self_study",
            "tenant_type": tenant_type,
            "topic_id": "topic-osmosis",
            "teacher_share": "share" if tenant_type == "school" else None,
        },
    }


@pytest.mark.asyncio
async def test_lecture_question_collects_with_paragraph_ref() -> None:
    store = _Store()
    row = await collect_from_envelope(_session(store), _lecture_envelope())
    assert isinstance(row, SchoolCollectedQuestion)
    assert row.mode == CollectionMode.LECTURE
    assert row.content_element_ref == "paragraph:p-9"
    assert row.lecture_question_id == "lq-1"
    assert row.teacher_activity_share == CollectionTeacherShare.SHARE
    assert len(store.rows) == 1


@pytest.mark.asyncio
async def test_private_school_question_stored_flagged_private() -> None:
    store = _Store()
    row = await collect_from_envelope(
        _session(store),
        _lecture_envelope(teacher_share="private"),
    )
    assert isinstance(row, SchoolCollectedQuestion)
    assert row.teacher_activity_share == CollectionTeacherShare.PRIVATE
    assert row.question_text == "Why does ice float?"


@pytest.mark.asyncio
async def test_self_study_question_collects_reference_mode() -> None:
    store = _Store()
    row = await collect_from_envelope(_session(store), _self_study_envelope())
    assert isinstance(row, IndependentCollectedQuestion)
    assert row.mode == CollectionMode.REFERENCE_SELF_STUDY
    assert row.content_element_ref == "material:mat-1"
    assert row.teacher_activity_share is None
    assert row.topic_id == "topic-osmosis"


@pytest.mark.asyncio
async def test_replay_does_not_duplicate() -> None:
    store = _Store()
    session = _session(store)
    first = await collect_from_envelope(session, _lecture_envelope())
    second = await collect_from_envelope(session, _lecture_envelope())
    assert first is second
    assert len(store.rows) == 1


@pytest.mark.asyncio
async def test_independent_event_does_not_write_school_row() -> None:
    store = _Store()
    row = await collect_from_envelope(
        _session(store),
        _self_study_envelope(tenant_type="independent"),
    )
    assert isinstance(row, IndependentCollectedQuestion)
    assert not any(isinstance(item, SchoolCollectedQuestion) for item in store.rows)


@pytest.mark.asyncio
async def test_school_self_study_collects_in_school_schema() -> None:
    store = _Store()
    row = await collect_from_envelope(
        _session(store),
        _self_study_envelope(tenant_type="school"),
    )
    assert isinstance(row, SchoolCollectedQuestion)
    assert row.mode == CollectionMode.REFERENCE_SELF_STUDY
