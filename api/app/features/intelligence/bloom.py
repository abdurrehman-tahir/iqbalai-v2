"""Bloom tagging for question-bank items — T-273.

Untagged items stay unpublished to consumers that require a Bloom level.
Diagnostic draws (T-274) may still use difficulty until tagging completes.
"""

from __future__ import annotations

import json
import re
from typing import Literal

import structlog
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.intelligence.models import (
    BloomLevel,
    IndependentQuestionBankItem,
    SchoolQuestionBankItem,
)
from app.infrastructure.llm.client import chat
from app.infrastructure.llm.prompts.bloom_classifier_v1 import (
    PROMPT_VERSION,
    BloomClassifierInput,
    BloomClassifierOutput,
    render,
)

logger = structlog.get_logger(__name__)

BankRow = SchoolQuestionBankItem | IndependentQuestionBankItem
_JSON_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)
BLOOM_BATCH_COST_CAP = 20


class InvalidBloomOutputError(ValueError):
    """Model output was not one of the six Bloom levels."""


def parse_bloom_output(raw: str) -> BloomClassifierOutput:
    text = _JSON_FENCE_RE.sub("", raw.strip()).strip()
    payload = json.loads(text)
    if not isinstance(payload, dict):
        raise InvalidBloomOutputError("bloom output must be a JSON object")
    try:
        return BloomClassifierOutput.model_validate(payload)
    except ValidationError as exc:
        raise InvalidBloomOutputError(str(exc)) from exc


async def classify_bloom_level(question_text: str) -> BloomLevel:
    prompt = render(BloomClassifierInput(question_text=question_text))
    raw = await chat(
        messages=[
            {"role": "system", "content": prompt.system},
            {"role": "user", "content": prompt.user},
        ],
        task="student_qa",
        temperature=prompt.temperature,
        max_tokens=prompt.max_tokens,
    )
    parsed = parse_bloom_output(raw)
    logger.info(
        "bloom_classified",
        prompt_version=PROMPT_VERSION,
        bloom_level=parsed.bloom_level,
    )
    return BloomLevel(parsed.bloom_level)


async def tag_bank_item(row: BankRow) -> BankRow:
    if row.bloom_level is not None:
        return row
    row.bloom_level = await classify_bloom_level(row.question_text)
    return row


async def tag_untagged_batch(
    session: AsyncSession,
    *,
    tenant_type: Literal["school", "independent"],
    tenant_scope: str,
    cost_cap: int = BLOOM_BATCH_COST_CAP,
) -> dict[str, int | bool]:
    """Tag up to ``cost_cap`` untagged items. Remaining items retry later."""
    rows: list[BankRow]
    if tenant_type == "independent":
        independent_rows = await session.scalars(
            select(IndependentQuestionBankItem).where(
                IndependentQuestionBankItem.tenant_scope == tenant_scope,
                IndependentQuestionBankItem.bloom_level.is_(None),
                IndependentQuestionBankItem.deleted_at.is_(None),
            )
        )
        rows = list(independent_rows.all())
    else:
        school_rows = await session.scalars(
            select(SchoolQuestionBankItem).where(
                SchoolQuestionBankItem.tenant_scope == tenant_scope,
                SchoolQuestionBankItem.bloom_level.is_(None),
                SchoolQuestionBankItem.deleted_at.is_(None),
            )
        )
        rows = list(school_rows.all())
    tagged = 0
    failed = 0
    for row in rows[: max(cost_cap, 0)]:
        try:
            await tag_bank_item(row)
            tagged += 1
        except (InvalidBloomOutputError, json.JSONDecodeError, RuntimeError, OSError) as exc:
            failed += 1
            logger.warning(
                "bloom_tag_failed",
                bank_id=row.id,
                error=str(exc),
            )
    remaining = max(len(rows) - tagged, 0)
    stopped_for_cap = len(rows) > cost_cap
    logger.info(
        "bloom_batch_complete",
        tagged=tagged,
        failed=failed,
        remaining=remaining,
        stopped_for_cap=stopped_for_cap,
        prompt_version=PROMPT_VERSION,
    )
    return {
        "tagged": tagged,
        "failed": failed,
        "remaining": remaining,
        "retry_later": stopped_for_cap or remaining > 0,
    }
