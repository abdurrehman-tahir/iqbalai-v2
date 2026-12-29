"""T-271 — formal persisted misconception vs knowledge-gap detector."""

from __future__ import annotations

import pytest

from app.features.intelligence.classifier import apply_classification, classify_collected_text
from app.features.intelligence.models import (
    CollectionClassification,
    CollectionMode,
    IntelligenceTenantType,
    SchoolCollectedQuestion,
)
from app.features.student_questions.classifier import classify_question
from app.infrastructure.llm.prompts.question_classifier_v1 import PROMPT_VERSION


def _row(text: str) -> SchoolCollectedQuestion:
    return SchoolCollectedQuestion(
        id="cq-1",
        tenant_type=IntelligenceTenantType.SCHOOL,
        student_user_id="stu-1",
        question_text=text,
        mode=CollectionMode.LECTURE,
        content_element_ref="paragraph:p-1",
    )


@pytest.mark.asyncio
async def test_llm_misconception_fixture(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _chat(**_kwargs: object) -> str:
        return (
            '{"classification":"misconception","confidence":0.9,'
            '"rationale":"asserted wrong model"}'
        )

    monkeypatch.setattr("app.features.intelligence.classifier.chat", _chat)
    label, version, source = await classify_collected_text(
        question_text="I think heavier objects always fall faster",
    )
    assert label == CollectionClassification.MISCONCEPTION
    assert version == PROMPT_VERSION
    assert source == "llm"


@pytest.mark.asyncio
async def test_llm_knowledge_gap_fixture(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _chat(**_kwargs: object) -> str:
        return (
            '{"classification":"knowledge_gap","confidence":0.8,'
            '"rationale":"asks for a definition"}'
        )

    monkeypatch.setattr("app.features.intelligence.classifier.chat", _chat)
    label, version, source = await classify_collected_text(
        question_text="What is osmosis?",
    )
    assert label == CollectionClassification.KNOWLEDGE_GAP
    assert version == PROMPT_VERSION
    assert source == "llm"


@pytest.mark.asyncio
async def test_llm_failure_falls_back_without_dropping_row(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def _chat(**_kwargs: object) -> str:
        raise RuntimeError("provider down")

    monkeypatch.setattr("app.features.intelligence.classifier.chat", _chat)
    row = _row("What is inertia?")
    updated = await apply_classification(row)
    assert updated is row
    assert updated.classification == CollectionClassification.KNOWLEDGE_GAP
    assert updated.classifier_prompt_version == PROMPT_VERSION
    assert updated.question_text == "What is inertia?"


def test_lecture_in_session_classifier_unchanged() -> None:
    out = classify_question(question_text="Explain Newton's third law")
    assert out.classification == "knowledge_gap"
