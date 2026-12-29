"""T-273 — Bloom tagging of question-bank items."""

from __future__ import annotations

import pytest

from app.features.intelligence.bloom import (
    InvalidBloomOutputError,
    classify_bloom_level,
    parse_bloom_output,
    tag_untagged_batch,
)
from app.features.intelligence.models import (
    BloomLevel,
    IntelligenceTenantType,
    QuestionBankSource,
    SchoolQuestionBankItem,
)
from app.infrastructure.llm.prompts.bloom_classifier_v1 import (
    PROMPT_VERSION,
    BloomClassifierInput,
    render,
)

_LEVELS = ("remember", "understand", "apply", "analyse", "evaluate", "create")


@pytest.mark.parametrize("level", list(_LEVELS))
def test_each_bloom_level_accepted(level: str) -> None:
    parsed = parse_bloom_output(f'{{"bloom_level":"{level}","rationale":"ok"}}')
    assert parsed.bloom_level == level


def test_invalid_bloom_output_rejected() -> None:
    with pytest.raises(InvalidBloomOutputError):
        parse_bloom_output('{"bloom_level":"memorize","rationale":"no"}')


def test_bloom_prompt_renders_version_and_question() -> None:
    prompt = render(BloomClassifierInput(question_text="What is inertia?"))
    assert prompt.version == PROMPT_VERSION
    assert "What is inertia?" in prompt.user
    assert "remember" in prompt.system


@pytest.mark.asyncio
async def test_classify_bloom_level_from_llm(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _chat(**_kwargs: object) -> str:
        return '{"bloom_level":"apply","rationale":"uses a rule"}'

    monkeypatch.setattr("app.features.intelligence.bloom.chat", _chat)
    assert await classify_bloom_level("A car brakes. What happens?") == BloomLevel.APPLY


@pytest.mark.asyncio
async def test_batch_tags_more_than_one_item(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _chat(**_kwargs: object) -> str:
        return '{"bloom_level":"understand","rationale":"explain"}'

    monkeypatch.setattr("app.features.intelligence.bloom.chat", _chat)
    rows = [
        SchoolQuestionBankItem(
            id=f"qb-{i}",
            tenant_type=IntelligenceTenantType.SCHOOL,
            tenant_scope="school-1",
            source=QuestionBankSource.COLLECTED,
            question_text=f"Question {i}?",
            content_hash=f"hash-{i}",
        )
        for i in range(2)
    ]

    class _Session:
        async def scalars(self, _stmt: object) -> object:
            class _R:
                def all(self) -> list[SchoolQuestionBankItem]:
                    return rows

            return _R()

    result = await tag_untagged_batch(
        _Session(),  # type: ignore[arg-type]
        tenant_type="school",
        tenant_scope="school-1",
        cost_cap=20,
    )
    assert result["tagged"] == 2
    assert rows[0].bloom_level == BloomLevel.UNDERSTAND
    assert rows[1].bloom_level == BloomLevel.UNDERSTAND


@pytest.mark.asyncio
async def test_over_cap_batch_stops_and_retries_later(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def _chat(**_kwargs: object) -> str:
        return '{"bloom_level":"remember","rationale":"fact"}'

    monkeypatch.setattr("app.features.intelligence.bloom.chat", _chat)
    rows = [
        SchoolQuestionBankItem(
            id=f"qb-{i}",
            tenant_type=IntelligenceTenantType.SCHOOL,
            tenant_scope="school-1",
            source=QuestionBankSource.QUIZ,
            question_text=f"Fact {i}?",
            content_hash=f"h-{i}",
        )
        for i in range(3)
    ]

    class _Session:
        async def scalars(self, _stmt: object) -> object:
            class _R:
                def all(self) -> list[SchoolQuestionBankItem]:
                    return rows

            return _R()

    result = await tag_untagged_batch(
        _Session(),  # type: ignore[arg-type]
        tenant_type="school",
        tenant_scope="school-1",
        cost_cap=2,
    )
    assert result["tagged"] == 2
    assert result["retry_later"] is True
    assert rows[2].bloom_level is None
