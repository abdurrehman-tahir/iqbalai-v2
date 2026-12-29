"""Question Bank hook for diagnostic questions — T-104 / T-274.

When enough banked items exist for the tenant, diagnostics draw from the bank
and prefer Bloom Understand/Apply. A short bank returns None so the caller
falls back to LLM generation (Flow 4 §3.6 / Flow 9 §3.3).
"""

from __future__ import annotations

from typing import Literal

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.diagnostics.schemas import DiagnosticQuestion
from app.features.intelligence.models import (
    BloomLevel,
    IndependentQuestionBankItem,
    SchoolQuestionBankItem,
)
from app.features.intelligence.schemas import QuestionBankAnswerPayload

logger = structlog.get_logger(__name__)

BankRow = SchoolQuestionBankItem | IndependentQuestionBankItem
_PREFERRED_BLOOM = frozenset({BloomLevel.UNDERSTAND, BloomLevel.APPLY})
# M-08 diagnostic length (T-104); keep in sync with question_generation.
MIN_QUESTIONS = 15
MAX_QUESTIONS = 25


def _choices_from_answer(raw: object) -> list[str]:
    try:
        payload = QuestionBankAnswerPayload.from_jsonb(raw)
    except ValueError:
        return []
    if not payload.options:
        return []
    return [str(item.get("text") or "") for item in payload.options if item.get("text")]


def _bloom_rank(row: BankRow) -> int:
    if row.bloom_level in _PREFERRED_BLOOM:
        return 0
    if row.bloom_level is None:
        return 1
    return 2


def _scope_rank(row: BankRow, *, subject_id: str | None, framework_id: str | None) -> int:
    wanted = subject_id or framework_id
    if wanted and row.topic_id == wanted:
        return 0
    return 1


def bank_row_to_diagnostic(row: BankRow) -> DiagnosticQuestion:
    return DiagnosticQuestion(
        id=row.id[:64],
        prompt=row.question_text[:4000],
        choices=_choices_from_answer(row.answer_jsonb),
        topic=(row.topic_id or "")[:255],
    )


async def _load_bank_rows(
    session: AsyncSession,
    *,
    tenant_kind: Literal["school", "independent"],
    tenant_scope: str,
) -> list[BankRow]:
    if tenant_kind == "independent":
        independent_rows = await session.scalars(
            select(IndependentQuestionBankItem).where(
                IndependentQuestionBankItem.tenant_scope == tenant_scope,
                IndependentQuestionBankItem.deleted_at.is_(None),
            )
        )
        return list(independent_rows.all())
    school_rows = await session.scalars(
        select(SchoolQuestionBankItem).where(
            SchoolQuestionBankItem.tenant_scope == tenant_scope,
            SchoolQuestionBankItem.deleted_at.is_(None),
        )
    )
    return list(school_rows.all())


async def try_question_bank(
    *,
    tenant_kind: str,
    subject_id: str | None = None,
    framework_id: str | None = None,
    grade_label: str = "",
    limit: int = 20,
    session: AsyncSession | None = None,
    tenant_scope: str | None = None,
) -> list[DiagnosticQuestion] | None:
    """Return banked questions when the tenant bank is large enough; else None."""
    _ = grade_label
    if session is None or not tenant_scope:
        return None
    tenant: Literal["school", "independent"] = (
        "independent" if tenant_kind == "independent" else "school"
    )
    rows = await _load_bank_rows(session, tenant_kind=tenant, tenant_scope=tenant_scope)
    needed = min(max(limit, MIN_QUESTIONS), MAX_QUESTIONS)
    if len(rows) < MIN_QUESTIONS:
        logger.info(
            "diagnostic_question_bank_short",
            tenant_kind=tenant,
            tenant_scope=tenant_scope,
            available=len(rows),
            needed=needed,
        )
        return None
    rows.sort(
        key=lambda row: (
            _bloom_rank(row),
            _scope_rank(row, subject_id=subject_id, framework_id=framework_id),
            row.id,
        )
    )
    selected = rows[:needed]
    questions = [bank_row_to_diagnostic(row) for row in selected]
    logger.info(
        "diagnostic_question_bank_hit",
        tenant_kind=tenant,
        tenant_scope=tenant_scope,
        count=len(questions),
        subject_id=subject_id,
        framework_id=framework_id,
    )
    return questions
