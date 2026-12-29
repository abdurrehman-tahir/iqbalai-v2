"""T-275 — unified priority question queue."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock

import pytest

from app.features.intelligence.models import (
    IndependentStudentQuestionQueueItem,
    IntelligenceTenantType,
    QueueReason,
    SchoolQuestionBankItem,
    SchoolStudentQuestionQueueItem,
)
from app.features.intelligence.queue import (
    REASON_PRIORITY,
    enqueue_flashcard_created,
    enqueue_question,
    next_due_item,
)
from app.features.student_highlights.models import (
    FlashcardSourceType,
    FlashcardStatus,
    HighlightTenantType,
    SchoolStudentFlashcard,
)

_NOW = datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc)


class _QueueStore:
    def __init__(self) -> None:
        self.rows: list[object] = []
        self.cards: dict[str, SchoolStudentFlashcard] = {}
        self.bank: list[SchoolQuestionBankItem] = []

    def add(self, row: object) -> None:
        self.rows.append(row)
        if isinstance(row, SchoolQuestionBankItem):
            self.bank.append(row)


def _sql(stmt: object) -> str:
    compile = getattr(stmt, "compile", None)
    if callable(compile):
        try:
            return str(compile(compile_kwargs={"literal_binds": True}))
        except Exception:
            return str(stmt)
    return str(stmt)


def _session(store: _QueueStore) -> AsyncMock:
    session = AsyncMock()

    async def _scalar(stmt: object) -> object | None:
        compiled = _sql(stmt)
        if "student_question_queue" in compiled:
            for row in store.rows:
                if (
                    isinstance(
                        row, (SchoolStudentQuestionQueueItem, IndependentStudentQuestionQueueItem)
                    )
                    and row.student_user_id in compiled
                    and row.question_id in compiled
                ):
                    return row
        if "question_bank" in compiled:
            return store.bank[0] if store.bank else None
        return None

    async def _scalars(stmt: object) -> object:
        compiled = _sql(stmt)
        rows = [
            row
            for row in store.rows
            if isinstance(
                row, (SchoolStudentQuestionQueueItem, IndependentStudentQuestionQueueItem)
            )
        ]
        if "independent" in compiled:
            rows = [row for row in rows if isinstance(row, IndependentStudentQuestionQueueItem)]
        else:
            rows = [row for row in rows if isinstance(row, SchoolStudentQuestionQueueItem)]
        rows = [row for row in rows if row.student_user_id in compiled]

        class _R:
            def first(self) -> object | None:
                ordered = sorted(rows, key=lambda r: (r.priority, r.scheduled_for))
                due = [r for r in ordered if r.scheduled_for <= _NOW]
                return due[0] if due else None

            def all(self) -> list[object]:
                return list(rows)

        return _R()

    async def _get(model: type[object], ident: str) -> object | None:
        if model is SchoolStudentFlashcard:
            return store.cards.get(ident)
        return None

    session.scalar = _scalar
    session.scalars = _scalars
    session.get = _get
    session.add = store.add
    session.flush = AsyncMock()
    return session


def _queue_row(
    *,
    student: str,
    question: str,
    reason: QueueReason,
    tenant: str = "school",
) -> SchoolStudentQuestionQueueItem | IndependentStudentQuestionQueueItem:
    if tenant == "independent":
        return IndependentStudentQuestionQueueItem(
            id=f"q-{student}-{reason.value}",
            student_user_id=student,
            question_id=question,
            scheduled_for=_NOW - timedelta(minutes=1),
            priority=REASON_PRIORITY[reason],
            reason=reason,
            context={},
        )
    return SchoolStudentQuestionQueueItem(
        id=f"q-{student}-{reason.value}",
        student_user_id=student,
        question_id=question,
        scheduled_for=_NOW - timedelta(minutes=1),
        priority=REASON_PRIORITY[reason],
        reason=reason,
        context={},
    )


@pytest.mark.asyncio
async def test_priority_order_gap_before_spaced() -> None:
    store = _QueueStore()
    store.rows = [
        _queue_row(student="s1", question="bank-a", reason=QueueReason.SPACED),
        _queue_row(student="s1", question="bank-b", reason=QueueReason.GAP),
    ]
    item = await next_due_item(
        _session(store), tenant_type="school", student_user_id="s1", now=_NOW
    )
    assert item is not None
    assert item.reason == QueueReason.GAP
    assert item.priority == 1


@pytest.mark.asyncio
async def test_gap_reason_unused_does_not_error() -> None:
    store = _QueueStore()
    store.rows = [_queue_row(student="s1", question="bank-a", reason=QueueReason.DAILY)]
    item = await next_due_item(
        _session(store), tenant_type="school", student_user_id="s1", now=_NOW
    )
    assert item is not None
    assert item.reason == QueueReason.DAILY


@pytest.mark.asyncio
async def test_student_cannot_read_another_students_queue() -> None:
    store = _QueueStore()
    store.rows = [_queue_row(student="s2", question="bank-a", reason=QueueReason.GAP)]
    item = await next_due_item(
        _session(store), tenant_type="school", student_user_id="s1", now=_NOW
    )
    assert item is None


@pytest.mark.asyncio
async def test_independent_queue_uses_independent_model() -> None:
    store = _QueueStore()
    row, created = await enqueue_question(
        _session(store),
        tenant_type="independent",
        student_user_id="ind-1",
        question_id="bank-ind",
        reason=QueueReason.SPACED,
        scheduled_for=_NOW,
    )
    assert created is True
    assert isinstance(row, IndependentStudentQuestionQueueItem)


@pytest.mark.asyncio
async def test_flashcard_event_creates_one_spaced_row(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _embed(_texts: list[str]) -> list[list[float]]:
        return [[0.1, 0.2]]

    monkeypatch.setattr("app.features.intelligence.bank.embed", _embed)
    store = _QueueStore()
    store.cards["fc-1"] = SchoolStudentFlashcard(
        id="fc-1",
        student_user_id="s1",
        lecture_id="lec-1",
        source_type=FlashcardSourceType.HIGHLIGHT,
        front_text="What is inertia?",
        back_text="Resistance to change",
        dedupe_hash="d" * 64,
        status=FlashcardStatus.ACTIVE,
        tenant_type=HighlightTenantType.SCHOOL,
        created_at=_NOW,
    )
    session = _session(store)
    first = await enqueue_flashcard_created(
        session,
        flashcard_id="fc-1",
        student_user_id="s1",
        school_id="school-1",
        created_at=_NOW,
    )
    second = await enqueue_flashcard_created(
        session,
        flashcard_id="fc-1",
        student_user_id="s1",
        school_id="school-1",
        created_at=_NOW,
    )
    assert first is not None
    assert first.reason == QueueReason.SPACED
    assert second is first
    queue_rows = [r for r in store.rows if isinstance(r, SchoolStudentQuestionQueueItem)]
    assert len(queue_rows) == 1
    _ = IntelligenceTenantType.SCHOOL
