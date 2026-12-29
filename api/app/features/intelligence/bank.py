"""Question bank ingest + dedupe — T-272 (Flow 9 §3.3 / #74)."""

from __future__ import annotations

import hashlib
import re
from typing import Any, Literal

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.intelligence.models import (
    IndependentQuestionBankItem,
    IntelligenceTenantType,
    QuestionBankDifficulty,
    QuestionBankSource,
    SchoolQuestionBankItem,
)
from app.features.intelligence.schemas import QuestionBankAnswerPayload
from app.infrastructure.rag.embedder import embed

logger = structlog.get_logger(__name__)

BankRow = SchoolQuestionBankItem | IndependentQuestionBankItem
_WS = re.compile(r"\s+")


class EmbeddingIngestError(RuntimeError):
    """Raised when BGE-M3 embed fails so Celery can retry without a half-row."""


def normalize_question_text(text: str) -> str:
    return _WS.sub(" ", text.strip().lower())


def content_hash(*, tenant_scope: str, topic_id: str | None, question_text: str) -> str:
    raw = f"{tenant_scope}|{topic_id or ''}|{normalize_question_text(question_text)}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _difficulty(value: str | None) -> QuestionBankDifficulty:
    if value in {item.value for item in QuestionBankDifficulty}:
        return QuestionBankDifficulty(str(value))
    return QuestionBankDifficulty.GRADE_DEFAULT


async def _embed_ref(question_text: str) -> str:
    try:
        vectors = await embed([question_text])
    except Exception as exc:
        raise EmbeddingIngestError(str(exc)) from exc
    if not vectors or not vectors[0]:
        raise EmbeddingIngestError("empty embedding")
    digest = hashlib.sha256(question_text.encode("utf-8")).hexdigest()[:32]
    return f"bge-m3:{digest}"


async def ingest_bank_item(
    session: AsyncSession,
    *,
    tenant_type: Literal["school", "independent"],
    tenant_scope: str,
    question_text: str,
    source: QuestionBankSource,
    topic_id: str | None = None,
    difficulty: str | None = None,
    answer: QuestionBankAnswerPayload | None = None,
    source_ref: str | None = None,
) -> tuple[BankRow, bool]:
    """Insert a bank row or return the existing duplicate. ``created`` is False on skip."""
    text = question_text.strip()
    if not text:
        raise ValueError("question_text is required")
    digest = content_hash(
        tenant_scope=tenant_scope,
        topic_id=topic_id,
        question_text=text,
    )
    existing: BankRow | None
    if tenant_type == "independent":
        existing = await session.scalar(
            select(IndependentQuestionBankItem).where(
                IndependentQuestionBankItem.tenant_scope == tenant_scope,
                IndependentQuestionBankItem.content_hash == digest,
                IndependentQuestionBankItem.deleted_at.is_(None),
            )
        )
    else:
        existing = await session.scalar(
            select(SchoolQuestionBankItem).where(
                SchoolQuestionBankItem.tenant_scope == tenant_scope,
                SchoolQuestionBankItem.content_hash == digest,
                SchoolQuestionBankItem.deleted_at.is_(None),
            )
        )
    if existing is not None:
        return existing, False

    embedding_ref = await _embed_ref(text)
    payload = (answer or QuestionBankAnswerPayload(text=text)).to_jsonb()
    row: BankRow
    if tenant_type == "independent":
        row = IndependentQuestionBankItem(
            tenant_type=IntelligenceTenantType.INDEPENDENT,
            tenant_scope=tenant_scope,
            topic_id=topic_id,
            difficulty=_difficulty(difficulty),
            source=source,
            question_text=text,
            answer_jsonb=payload,
            embedding_ref=embedding_ref,
            content_hash=digest,
            source_ref=source_ref,
        )
    else:
        row = SchoolQuestionBankItem(
            tenant_type=IntelligenceTenantType.SCHOOL,
            tenant_scope=tenant_scope,
            topic_id=topic_id,
            difficulty=_difficulty(difficulty),
            source=source,
            question_text=text,
            answer_jsonb=payload,
            embedding_ref=embedding_ref,
            content_hash=digest,
            source_ref=source_ref,
        )
    session.add(row)
    await session.flush()
    logger.info(
        "question_bank_ingested",
        tenant_type=tenant_type,
        source=source.value,
        content_hash=digest,
        source_ref=source_ref,
    )
    return row, True


async def ingest_quiz_stem(
    session: AsyncSession,
    *,
    tenant_type: Literal["school", "independent"],
    tenant_scope: str,
    question_id: str,
    stem: str,
    difficulty: str | None,
    topic_id: str | None,
    correct_answer: str,
    options: list[object],
) -> tuple[BankRow, bool]:
    option_payload: list[dict[str, str]] = []
    for item in options:
        if isinstance(item, dict):
            option_payload.append(
                {
                    "key": str(item.get("key") or ""),
                    "text": str(item.get("text") or ""),
                }
            )
    return await ingest_bank_item(
        session,
        tenant_type=tenant_type,
        tenant_scope=tenant_scope,
        question_text=stem,
        source=QuestionBankSource.QUIZ,
        topic_id=topic_id,
        difficulty=difficulty,
        answer=QuestionBankAnswerPayload(correct_key=correct_answer, options=option_payload),
        source_ref=question_id,
    )


async def ingest_collected_question(
    session: AsyncSession,
    *,
    tenant_type: Literal["school", "independent"],
    tenant_scope: str,
    collected_id: str,
    question_text: str,
    topic_id: str | None,
) -> tuple[BankRow, bool]:
    return await ingest_bank_item(
        session,
        tenant_type=tenant_type,
        tenant_scope=tenant_scope,
        question_text=question_text,
        source=QuestionBankSource.COLLECTED,
        topic_id=topic_id,
        answer=QuestionBankAnswerPayload(text=question_text),
        source_ref=collected_id,
    )


async def list_bank_items(
    session: AsyncSession,
    *,
    tenant_type: Literal["school", "independent"],
    tenant_scope: str,
    limit: int = 50,
) -> list[BankRow]:
    if tenant_type == "independent":
        independent_rows = await session.scalars(
            select(IndependentQuestionBankItem)
            .where(
                IndependentQuestionBankItem.tenant_scope == tenant_scope,
                IndependentQuestionBankItem.deleted_at.is_(None),
            )
            .limit(limit)
        )
        return list(independent_rows.all())
    school_rows = await session.scalars(
        select(SchoolQuestionBankItem)
        .where(
            SchoolQuestionBankItem.tenant_scope == tenant_scope,
            SchoolQuestionBankItem.deleted_at.is_(None),
        )
        .limit(limit)
    )
    return list(school_rows.all())


def bank_item_to_dict(row: BankRow) -> dict[str, Any]:
    bloom = row.bloom_level.value if row.bloom_level is not None else None
    return {
        "id": row.id,
        "tenant_type": row.tenant_type.value,
        "tenant_scope": row.tenant_scope,
        "topic_id": row.topic_id,
        "difficulty": row.difficulty.value,
        "bloom_level": bloom,
        "source": row.source.value,
        "question_text": row.question_text,
        "content_hash": row.content_hash,
        "embedding_ref": row.embedding_ref,
        "source_ref": row.source_ref,
    }
