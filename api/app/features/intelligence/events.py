"""Durable Flow 9 collector consumer — T-270 (ARCH §9.8 / §9.10)."""

from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any, Literal

import structlog

from app.db.session import async_session_factory
from app.features.intelligence.bank import ingest_collected_question
from app.features.intelligence.classifier import apply_classification
from app.features.intelligence.collector import COLLECT_EVENT_TYPES, collect_from_envelope
from app.features.intelligence.queue import enqueue_flashcard_created
from app.infrastructure.events.consumer import consume

logger = structlog.get_logger(__name__)

INTELLIGENCE_COLLECTOR = "intelligence-question-collector"
INTELLIGENCE_QUEUE = "intelligence-question-queue"
FLASHCARD_CREATED = "student.flashcard.created"


async def handle_intelligence_collect_event(envelope: dict[str, Any]) -> None:
    """Persist a collected_questions row for lecture + self-study asks."""
    event_type = str(envelope.get("event_type") or "")
    if event_type not in COLLECT_EVENT_TYPES:
        return
    payload = envelope.get("payload")
    data = payload if isinstance(payload, dict) else {}
    highlight = data.get("highlight_text")
    excerpt = str(data.get("lecture_excerpt") or "")
    async with async_session_factory() as session:
        row = await collect_from_envelope(session, envelope)
        if row is not None:
            await apply_classification(
                row,
                highlight_text=str(highlight) if highlight else None,
                lecture_excerpt=excerpt,
            )
            tenant: Literal["school", "independent"] = (
                "independent" if row.tenant_type.value == "independent" else "school"
            )
            scope = str(envelope.get("tenant_id") or data.get("school_id") or row.student_user_id)
            try:
                await ingest_collected_question(
                    session,
                    tenant_type=tenant,
                    tenant_scope=scope,
                    collected_id=row.id,
                    question_text=row.question_text,
                    topic_id=row.topic_id,
                )
            except Exception as ingest_exc:
                logger.warning(
                    "question_bank_collected_ingest_failed",
                    collected_id=row.id,
                    error=str(ingest_exc),
                )
        await session.commit()


async def run_intelligence_collector() -> None:
    """Subscribe the three locked/live question-asked subjects."""
    await asyncio.gather(
        consume(
            "student.question.asked",
            handle_intelligence_collect_event,
            durable_name=f"{INTELLIGENCE_COLLECTOR}-m12",
        ),
        consume(
            "student.lecture.question_asked",
            handle_intelligence_collect_event,
            durable_name=f"{INTELLIGENCE_COLLECTOR}-arch",
        ),
        consume(
            "student.qa.asked",
            handle_intelligence_collect_event,
            durable_name=f"{INTELLIGENCE_COLLECTOR}-qa",
        ),
    )


async def handle_flashcard_created_event(envelope: dict[str, Any]) -> None:
    """Enqueue a spaced queue row when M-15 publishes ``student.flashcard.created``."""
    event_type = str(envelope.get("event_type") or "")
    if event_type and event_type != FLASHCARD_CREATED:
        return
    payload = envelope.get("payload")
    data = payload if isinstance(payload, dict) else {}
    flashcard_id = str(data.get("flashcard_id") or "")
    student_user_id = str(data.get("student_user_id") or "")
    school_id = str(data.get("school_id") or envelope.get("tenant_id") or "")
    if not flashcard_id or not student_user_id:
        return
    created_raw = data.get("created_at")
    created_at = None
    if isinstance(created_raw, str) and created_raw:
        created_at = datetime.fromisoformat(created_raw.replace("Z", "+00:00"))
    async with async_session_factory() as session:
        await enqueue_flashcard_created(
            session,
            flashcard_id=flashcard_id,
            student_user_id=student_user_id,
            school_id=school_id,
            created_at=created_at,
        )
        await session.commit()


async def run_intelligence_queue_consumer() -> None:
    """Subscribe the live M-15 flashcard-created subject."""
    await consume(
        FLASHCARD_CREATED,
        handle_flashcard_created_event,
        durable_name=INTELLIGENCE_QUEUE,
    )
