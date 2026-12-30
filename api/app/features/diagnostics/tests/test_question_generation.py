"""Diagnostic question generation tests — T-104."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock

import pytest

from app.core.exceptions import ValidationError
from app.features.diagnostics.question_bank import try_question_bank
from app.features.diagnostics.question_generation import (
    GENERATION_FAILED_MESSAGE,
    generate_diagnostic_questions,
)
from app.features.diagnostics.schemas import DiagnosticQuestion
from app.features.intelligence.models import (
    BloomLevel,
    IntelligenceTenantType,
    QuestionBankSource,
    SchoolQuestionBankItem,
)


def _llm_payload(count: int = 20) -> str:
    questions = [
        {
            "id": f"q{i}",
            "prompt": f"Question {i} about Newton?",
            "choices": ["A", "B", "C", "D"],
            "topic": "Mechanics",
        }
        for i in range(1, count + 1)
    ]
    return json.dumps({"questions": questions})


@pytest.mark.asyncio
async def test_school_generation_uses_llm_when_bank_empty(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.features.diagnostics.question_generation.try_question_bank",
        AsyncMock(return_value=None),
    )
    monkeypatch.setattr(
        "app.features.diagnostics.question_generation.chat",
        AsyncMock(return_value=_llm_payload(20)),
    )
    questions = await generate_diagnostic_questions(
        tenant_kind="school",
        grade_label="Grade 9",
        subject_name="Physics",
        subject_id="subj-1",
        context_json={"chapters": [{"title": "Mechanics"}]},
        question_count=20,
    )
    assert 15 <= len(questions) <= 25
    first = questions[0]
    assert isinstance(first, dict)
    assert first["id"] == "q1"


@pytest.mark.asyncio
async def test_independent_generation_calibrated_by_framework_topics(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    chat_mock = AsyncMock(return_value=_llm_payload(18))
    monkeypatch.setattr(
        "app.features.diagnostics.question_generation.try_question_bank",
        AsyncMock(return_value=None),
    )
    monkeypatch.setattr(
        "app.features.diagnostics.question_generation.chat",
        chat_mock,
    )
    questions = await generate_diagnostic_questions(
        tenant_kind="independent",
        framework_name="Matric Punjab",
        framework_id="fw-1",
        context_json={
            "topics": [
                {"topic_name": "Optics", "priority_weight": 0.95},
                {"topic_name": "Waves", "priority_weight": 0.4},
            ]
        },
        question_count=18,
    )
    assert len(questions) == 18
    assert chat_mock.await_args is not None
    call_kwargs = chat_mock.await_args.kwargs
    assert call_kwargs["task"] == "diagnostic_generate"
    assert "Optics" in call_kwargs["messages"][1]["content"]


def _bank_row(
    index: int,
    *,
    bloom: BloomLevel | None = None,
    topic_id: str = "s1",
    tenant_scope: str = "school-1",
) -> SchoolQuestionBankItem:
    return SchoolQuestionBankItem(
        id=f"qb-{index:02d}",
        tenant_type=IntelligenceTenantType.SCHOOL,
        tenant_scope=tenant_scope,
        topic_id=topic_id,
        source=QuestionBankSource.QUIZ,
        question_text=f"Banked question {index}?",
        answer_jsonb={
            "correct_key": "A",
            "options": [
                {"key": "A", "text": "Yes"},
                {"key": "B", "text": "No"},
            ],
        },
        content_hash=f"hash-{index}",
        bloom_level=bloom,
    )


class _BankSession:
    def __init__(self, rows: list[SchoolQuestionBankItem]) -> None:
        self.rows = rows

    async def scalars(self, _stmt: object) -> object:
        rows = self.rows

        class _R:
            def all(self) -> list[SchoolQuestionBankItem]:
                return rows

        return _R()


@pytest.mark.asyncio
async def test_question_bank_hit_returns_banked_questions() -> None:
    rows = [_bank_row(i, bloom=BloomLevel.REMEMBER) for i in range(16)]
    rows[0].bloom_level = BloomLevel.APPLY
    rows[1].bloom_level = BloomLevel.UNDERSTAND
    result = await try_question_bank(
        tenant_kind="school",
        subject_id="s1",
        limit=20,
        session=_BankSession(rows),  # type: ignore[arg-type]
        tenant_scope="school-1",
    )
    assert result is not None
    assert 15 <= len(result) <= 25
    assert result[0].id in {"qb-00", "qb-01"}
    assert all(isinstance(item, DiagnosticQuestion) for item in result)
    assert result[0].prompt.startswith("Banked question")


@pytest.mark.asyncio
async def test_empty_bank_falls_back_for_llm() -> None:
    assert (
        await try_question_bank(
            tenant_kind="school",
            subject_id="s1",
            session=_BankSession([]),  # type: ignore[arg-type]
            tenant_scope="school-1",
        )
        is None
    )


@pytest.mark.asyncio
async def test_school_hook_does_not_query_independent_rows() -> None:
    from app.features.intelligence.models import IndependentQuestionBankItem

    captured: list[object] = []

    class _Capture:
        async def scalars(self, stmt: object) -> object:
            captured.append(stmt)

            class _R:
                def all(self) -> list[object]:
                    return []

            return _R()

    await try_question_bank(
        tenant_kind="school",
        session=_Capture(),  # type: ignore[arg-type]
        tenant_scope="school-1",
    )
    compiled = str(captured[0])
    assert "school.question_bank" in compiled
    assert "independent.question_bank" not in compiled
    assert IndependentQuestionBankItem.__table__.schema == "independent"


@pytest.mark.asyncio
async def test_generation_uses_banked_items_without_llm(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    banked = [
        DiagnosticQuestion(id=f"b{i}", prompt=f"Bank {i}", choices=["A", "B"], topic="s1")
        for i in range(18)
    ]
    chat_mock = AsyncMock(return_value=_llm_payload(20))
    monkeypatch.setattr(
        "app.features.diagnostics.question_generation.try_question_bank",
        AsyncMock(return_value=banked),
    )
    monkeypatch.setattr(
        "app.features.diagnostics.question_generation.chat",
        chat_mock,
    )
    questions = await generate_diagnostic_questions(
        tenant_kind="school",
        subject_id="subj-1",
        question_count=20,
    )
    assert len(questions) == 18
    first = questions[0]
    assert isinstance(first, dict)
    assert first["id"] == "b0"
    chat_mock.assert_not_called()


@pytest.mark.asyncio
async def test_generation_retries_then_clear_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.features.diagnostics.question_generation.try_question_bank",
        AsyncMock(return_value=None),
    )
    monkeypatch.setattr(
        "app.features.diagnostics.question_generation.chat",
        AsyncMock(side_effect=RuntimeError("upstream down")),
    )
    monkeypatch.setattr(
        "app.features.diagnostics.question_generation.asyncio.sleep",
        AsyncMock(),
    )
    with pytest.raises(ValidationError, match="Could not generate"):
        await generate_diagnostic_questions(
            tenant_kind="school",
            grade_label="9",
            subject_name="Math",
            question_count=20,
        )


@pytest.mark.asyncio
async def test_rejects_out_of_range_count_from_llm(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.features.diagnostics.question_generation.try_question_bank",
        AsyncMock(return_value=None),
    )
    monkeypatch.setattr(
        "app.features.diagnostics.question_generation.chat",
        AsyncMock(return_value=_llm_payload(5)),
    )
    monkeypatch.setattr(
        "app.features.diagnostics.question_generation.asyncio.sleep",
        AsyncMock(),
    )
    with pytest.raises(ValidationError) as exc:
        await generate_diagnostic_questions(
            tenant_kind="school",
            subject_name="Physics",
            question_count=20,
        )
    assert GENERATION_FAILED_MESSAGE in str(exc.value) or "15" in str(exc.value)
