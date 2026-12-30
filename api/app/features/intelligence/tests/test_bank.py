"""T-272 — question bank ingest + dedupe."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from app.features.intelligence.bank import (
    EmbeddingIngestError,
    ingest_collected_question,
    ingest_quiz_stem,
)
from app.features.intelligence.models import (
    IndependentQuestionBankItem,
    QuestionBankSource,
    SchoolQuestionBankItem,
)


class _Store:
    def __init__(self) -> None:
        self.rows: list[object] = []

    def add(self, row: object) -> None:
        self.rows.append(row)


def _session(store: _Store) -> AsyncMock:
    session = AsyncMock()

    async def _scalar(_stmt: object) -> object | None:
        return store.rows[0] if store.rows else None

    session.scalar = _scalar
    session.add = store.add
    session.flush = AsyncMock()
    return session


@pytest.mark.asyncio
async def test_quiz_stem_ingests_source_quiz(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _embed(_texts: list[str]) -> list[list[float]]:
        return [[0.1, 0.2]]

    monkeypatch.setattr("app.features.intelligence.bank.embed", _embed)
    store = _Store()
    row, created = await ingest_quiz_stem(
        _session(store),
        tenant_type="school",
        tenant_scope="school-1",
        question_id="qq-1",
        stem="What is inertia?",
        difficulty="conceptual",
        topic_id="lec-1",
        correct_answer="A",
        options=[{"key": "A", "text": "resistance to change"}],
    )
    assert created is True
    assert isinstance(row, SchoolQuestionBankItem)
    assert row.source == QuestionBankSource.QUIZ
    assert row.embedding_ref is not None


@pytest.mark.asyncio
async def test_collected_question_ingests_source_collected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def _embed(_texts: list[str]) -> list[list[float]]:
        return [[0.1, 0.2]]

    monkeypatch.setattr("app.features.intelligence.bank.embed", _embed)
    store = _Store()
    row, created = await ingest_collected_question(
        _session(store),
        tenant_type="school",
        tenant_scope="school-1",
        collected_id="cq-1",
        question_text="Why does ice float?",
        topic_id="topic-1",
    )
    assert created is True
    assert row.source == QuestionBankSource.COLLECTED


@pytest.mark.asyncio
async def test_duplicate_stem_skipped(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _embed(_texts: list[str]) -> list[list[float]]:
        return [[0.1, 0.2]]

    monkeypatch.setattr("app.features.intelligence.bank.embed", _embed)
    store = _Store()
    session = _session(store)
    first, created_first = await ingest_collected_question(
        session,
        tenant_type="school",
        tenant_scope="school-1",
        collected_id="cq-1",
        question_text="Why does ice float?",
        topic_id="topic-1",
    )
    second, created_second = await ingest_collected_question(
        session,
        tenant_type="school",
        tenant_scope="school-1",
        collected_id="cq-2",
        question_text="Why does ice float?",
        topic_id="topic-1",
    )
    assert created_first is True
    assert created_second is False
    assert first is second
    assert len(store.rows) == 1


@pytest.mark.asyncio
async def test_independent_bank_uses_independent_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def _embed(_texts: list[str]) -> list[list[float]]:
        return [[0.1, 0.2]]

    monkeypatch.setattr("app.features.intelligence.bank.embed", _embed)
    store = _Store()
    row, created = await ingest_collected_question(
        _session(store),
        tenant_type="independent",
        tenant_scope="ind-1",
        collected_id="cq-ind",
        question_text="Explain osmosis",
        topic_id=None,
    )
    assert created is True
    assert isinstance(row, IndependentQuestionBankItem)


@pytest.mark.asyncio
async def test_embedding_failure_does_not_insert(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _embed(_texts: list[str]) -> list[list[float]]:
        raise RuntimeError("infinity down")

    monkeypatch.setattr("app.features.intelligence.bank.embed", _embed)
    store = _Store()
    with pytest.raises(EmbeddingIngestError):
        await ingest_collected_question(
            _session(store),
            tenant_type="school",
            tenant_scope="school-1",
            collected_id="cq-1",
            question_text="Why does ice float?",
            topic_id="topic-1",
        )
    assert store.rows == []


@pytest.mark.asyncio
async def test_cross_tenant_scopes_are_distinct(monkeypatch: pytest.MonkeyPatch) -> None:
    hashes: list[str] = []

    async def _embed(_texts: list[str]) -> list[list[float]]:
        return [[0.1]]

    monkeypatch.setattr("app.features.intelligence.bank.embed", _embed)
    school_store = _Store()
    school, _ = await ingest_collected_question(
        _session(school_store),
        tenant_type="school",
        tenant_scope="school-a",
        collected_id="cq-a",
        question_text="Same stem",
        topic_id="t1",
    )
    hashes.append(school.content_hash)
    ind_store = _Store()
    independent, _ = await ingest_collected_question(
        _session(ind_store),
        tenant_type="independent",
        tenant_scope="ind-1",
        collected_id="cq-b",
        question_text="Same stem",
        topic_id="t1",
    )
    assert school.content_hash != independent.content_hash
    assert hashes[0] != independent.content_hash
