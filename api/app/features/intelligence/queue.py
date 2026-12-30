"""Unified student question queue — T-275 (Flow 9 §3.4 / #76).

Priority: gap (1) → repeat (2) → spaced (3) → daily (4).
``scheduled_for`` is provisional until M-18d FSRS overwrites it.
Gap-recovery producers arrive in M-18c; an empty gap slot is valid.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.intelligence.bank import ingest_bank_item
from app.features.intelligence.models import (
    IndependentQuestionBankItem,
    IndependentStudentQuestionQueueItem,
    QuestionBankSource,
    QueueReason,
    SchoolQuestionBankItem,
    SchoolStudentQuestionQueueItem,
)
from app.features.intelligence.schemas import QueueContext
from app.features.student_highlights.models import SchoolStudentFlashcard

logger = structlog.get_logger(__name__)

QueueRow = SchoolStudentQuestionQueueItem | IndependentStudentQuestionQueueItem

REASON_PRIORITY: dict[QueueReason, int] = {
    QueueReason.GAP: 1,
    QueueReason.REPEAT: 2,
    QueueReason.SPACED: 3,
    QueueReason.DAILY: 4,
}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


async def enqueue_question(
    session: AsyncSession,
    *,
    tenant_type: Literal["school", "independent"],
    student_user_id: str,
    question_id: str,
    reason: QueueReason,
    scheduled_for: datetime | None = None,
    context: QueueContext | None = None,
) -> tuple[QueueRow, bool]:
    """Insert a queue row or return the existing unique (student, question, reason)."""
    existing: QueueRow | None
    if tenant_type == "independent":
        existing = await session.scalar(
            select(IndependentStudentQuestionQueueItem).where(
                IndependentStudentQuestionQueueItem.student_user_id == student_user_id,
                IndependentStudentQuestionQueueItem.question_id == question_id,
                IndependentStudentQuestionQueueItem.reason == reason,
                IndependentStudentQuestionQueueItem.deleted_at.is_(None),
            )
        )
    else:
        existing = await session.scalar(
            select(SchoolStudentQuestionQueueItem).where(
                SchoolStudentQuestionQueueItem.student_user_id == student_user_id,
                SchoolStudentQuestionQueueItem.question_id == question_id,
                SchoolStudentQuestionQueueItem.reason == reason,
                SchoolStudentQuestionQueueItem.deleted_at.is_(None),
            )
        )
    if existing is not None:
        return existing, False
    row: QueueRow
    payload = (context or QueueContext()).to_jsonb()
    when = scheduled_for or _utcnow()
    if tenant_type == "independent":
        row = IndependentStudentQuestionQueueItem(
            student_user_id=student_user_id,
            question_id=question_id,
            scheduled_for=when,
            priority=REASON_PRIORITY[reason],
            reason=reason,
            context=payload,
        )
    else:
        row = SchoolStudentQuestionQueueItem(
            student_user_id=student_user_id,
            question_id=question_id,
            scheduled_for=when,
            priority=REASON_PRIORITY[reason],
            reason=reason,
            context=payload,
        )
    session.add(row)
    await session.flush()
    logger.info(
        "question_queue_enqueued",
        tenant_type=tenant_type,
        student_user_id=student_user_id,
        question_id=question_id,
        reason=reason.value,
        priority=REASON_PRIORITY[reason],
    )
    return row, True


async def next_due_item(
    session: AsyncSession,
    *,
    tenant_type: Literal["school", "independent"],
    student_user_id: str,
    now: datetime | None = None,
) -> QueueRow | None:
    """Highest-priority due row for this student only. Gap slots may be empty."""
    cutoff = now or _utcnow()
    if tenant_type == "independent":
        independent_rows = await session.scalars(
            select(IndependentStudentQuestionQueueItem)
            .where(
                IndependentStudentQuestionQueueItem.student_user_id == student_user_id,
                IndependentStudentQuestionQueueItem.deleted_at.is_(None),
                IndependentStudentQuestionQueueItem.scheduled_for <= cutoff,
            )
            .order_by(
                IndependentStudentQuestionQueueItem.priority.asc(),
                IndependentStudentQuestionQueueItem.scheduled_for.asc(),
            )
            .limit(1)
        )
        return independent_rows.first()
    school_rows = await session.scalars(
        select(SchoolStudentQuestionQueueItem)
        .where(
            SchoolStudentQuestionQueueItem.student_user_id == student_user_id,
            SchoolStudentQuestionQueueItem.deleted_at.is_(None),
            SchoolStudentQuestionQueueItem.scheduled_for <= cutoff,
        )
        .order_by(
            SchoolStudentQuestionQueueItem.priority.asc(),
            SchoolStudentQuestionQueueItem.scheduled_for.asc(),
        )
        .limit(1)
    )
    return school_rows.first()


async def enqueue_flashcard_created(
    session: AsyncSession,
    *,
    flashcard_id: str,
    student_user_id: str,
    school_id: str,
    created_at: datetime | None = None,
) -> QueueRow | None:
    """Turn a school flashcard into a spaced queue row (idempotent)."""
    card = await session.get(SchoolStudentFlashcard, flashcard_id)
    if card is None or card.student_user_id != student_user_id:
        logger.warning(
            "question_queue_flashcard_missing",
            flashcard_id=flashcard_id,
            student_user_id=student_user_id,
        )
        return None
    bank_row, _created = await ingest_bank_item(
        session,
        tenant_type="school",
        tenant_scope=school_id or student_user_id,
        question_text=card.front_text,
        source=QuestionBankSource.GENERATED,
        topic_id=card.lecture_id,
        source_ref=card.id,
    )
    scheduled = created_at or card.created_at or _utcnow()
    if scheduled.tzinfo is None:
        scheduled = scheduled.replace(tzinfo=timezone.utc)
    row, _inserted = await enqueue_question(
        session,
        tenant_type="school",
        student_user_id=student_user_id,
        question_id=bank_row.id,
        reason=QueueReason.SPACED,
        scheduled_for=scheduled,
        context=QueueContext(flashcard_id=card.id, topic_id=card.lecture_id),
    )
    return row


async def flashcard_due_map(
    session: AsyncSession,
    *,
    student_user_id: str,
) -> dict[str, datetime]:
    """Map flashcard_id → provisional scheduled_for for the Flow 8 due list."""
    rows = list(
        (
            await session.scalars(
                select(SchoolStudentQuestionQueueItem).where(
                    SchoolStudentQuestionQueueItem.student_user_id == student_user_id,
                    SchoolStudentQuestionQueueItem.deleted_at.is_(None),
                )
            )
        ).all()
    )
    due: dict[str, datetime] = {}
    for row in rows:
        context = QueueContext.from_jsonb(row.context)
        if context.flashcard_id:
            due[context.flashcard_id] = row.scheduled_for
    return due


async def bank_prompt(
    session: AsyncSession,
    question_id: str,
    *,
    tenant_type: Literal["school", "independent"] = "school",
) -> str:
    if tenant_type == "independent":
        independent = await session.get(IndependentQuestionBankItem, question_id)
        return independent.question_text if independent is not None else ""
    school = await session.get(SchoolQuestionBankItem, question_id)
    return school.question_text if school is not None else ""
