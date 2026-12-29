"""T-277 — backend observables: persist, bank diagnostic draw, flashcard enqueue."""

from __future__ import annotations

import pytest

from app.features.diagnostics.question_bank import try_question_bank
from app.features.diagnostics.tests.test_question_generation import _bank_row, _BankSession
from app.features.intelligence.models import BloomLevel, QueueReason
from app.features.intelligence.queue import enqueue_flashcard_created
from app.features.intelligence.tests.test_queue import _NOW, _QueueStore, _session
from app.features.student_highlights.models import (
    FlashcardSourceType,
    FlashcardStatus,
    HighlightTenantType,
    SchoolStudentFlashcard,
)


@pytest.mark.asyncio
async def test_diagnostic_uses_bank_when_seeded() -> None:
    rows = [_bank_row(i, bloom=BloomLevel.UNDERSTAND) for i in range(16)]
    result = await try_question_bank(
        tenant_kind="school",
        subject_id="s1",
        session=_BankSession(rows),  # type: ignore[arg-type]
        tenant_scope="school-1",
    )
    assert result is not None
    assert result[0].prompt.startswith("Banked question")


@pytest.mark.asyncio
async def test_flashcard_create_enqueues_spaced_row(monkeypatch: pytest.MonkeyPatch) -> None:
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
    row = await enqueue_flashcard_created(
        _session(store),
        flashcard_id="fc-1",
        student_user_id="s1",
        school_id="school-1",
        created_at=_NOW,
    )
    assert row is not None
    assert row.reason == QueueReason.SPACED
