"""Copy lecture + self-study asks into the Flow 9 collection store — T-270."""

from __future__ import annotations

from typing import Any, Literal

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.intelligence.models import (
    CollectionMode,
    CollectionTeacherShare,
    IndependentCollectedQuestion,
    IntelligenceTenantType,
    SchoolCollectedQuestion,
)
from app.features.student_privacy.service import student_allows_teacher_share

logger = structlog.get_logger(__name__)

LECTURE_EVENT_TYPES = frozenset(
    {
        "student.question.asked",
        "student.lecture.question_asked",
    }
)
SELF_STUDY_EVENT_TYPES = frozenset({"student.qa.asked"})
COLLECT_EVENT_TYPES = LECTURE_EVENT_TYPES | SELF_STUDY_EVENT_TYPES


def _payload(envelope: dict[str, Any]) -> dict[str, Any]:
    raw = envelope.get("payload")
    return raw if isinstance(raw, dict) else {}


def _content_ref(*, payload: dict[str, Any], lecture_id: str, question_id: str) -> str:
    existing = payload.get("content_element_ref")
    if isinstance(existing, str) and existing.strip():
        return existing.strip()[:255]
    paragraph_id = payload.get("paragraph_id")
    if paragraph_id:
        return f"paragraph:{paragraph_id}"[:255]
    chunk_id = payload.get("source_chunk_id")
    if chunk_id:
        return f"chunk:{chunk_id}"[:255]
    material_id = payload.get("material_id")
    if material_id:
        return f"material:{material_id}"[:255]
    if lecture_id:
        return f"lecture:{lecture_id}"[:255]
    session_id = payload.get("session_id")
    if session_id:
        return f"session:{session_id}"[:255]
    return f"question:{question_id}"[:255]


def _mode_for(event_type: str, payload: dict[str, Any]) -> CollectionMode:
    collection_mode = str(payload.get("collection_mode") or "")
    interaction_mode = str(payload.get("mode") or "")
    if (
        event_type in SELF_STUDY_EVENT_TYPES
        or collection_mode == CollectionMode.REFERENCE_SELF_STUDY.value
        or interaction_mode in {"self_study", CollectionMode.REFERENCE_SELF_STUDY.value}
    ):
        return CollectionMode.REFERENCE_SELF_STUDY
    return CollectionMode.LECTURE


async def _share_stamp(
    session: AsyncSession,
    *,
    tenant_type: str,
    student_user_id: str,
    payload: dict[str, Any],
) -> CollectionTeacherShare | None:
    if tenant_type != "school":
        return None
    raw = payload.get("teacher_share") or payload.get("teacher_activity_share")
    if raw in {"share", "private"}:
        return CollectionTeacherShare(str(raw))
    allows = await student_allows_teacher_share(session, student_user_id)
    return CollectionTeacherShare.SHARE if allows else CollectionTeacherShare.PRIVATE


async def collect_from_envelope(
    session: AsyncSession,
    envelope: dict[str, Any],
) -> SchoolCollectedQuestion | IndependentCollectedQuestion | None:
    """Idempotently persist one asked-question event into ``collected_questions``."""
    event_type = str(envelope.get("event_type") or "")
    if event_type not in COLLECT_EVENT_TYPES:
        return None
    payload = _payload(envelope)
    question_id = str(payload.get("question_id") or envelope.get("event_id") or "")
    student_user_id = str(payload.get("student_user_id") or envelope.get("user_id") or "")
    question_text = str(payload.get("question_text") or "").strip()
    if not question_id or not student_user_id or not question_text:
        logger.info("intelligence_collect_skipped_incomplete", event_type=event_type)
        return None

    tenant_type: Literal["school", "independent"] = (
        "independent"
        if str(envelope.get("tenant_type") or payload.get("tenant_type") or "school")
        == "independent"
        else "school"
    )
    lecture_id = str(envelope.get("lecture_id") or payload.get("lecture_id") or "")
    mode = _mode_for(event_type, payload)
    topic_raw = payload.get("topic_id")
    topic_id = str(topic_raw)[:64] if topic_raw else None
    source_event_id = question_id[:64]
    share = await _share_stamp(
        session,
        tenant_type=tenant_type,
        student_user_id=student_user_id,
        payload=payload,
    )

    if tenant_type == "independent":
        existing_ind = await session.scalar(
            select(IndependentCollectedQuestion).where(
                IndependentCollectedQuestion.source_event_id == source_event_id,
                IndependentCollectedQuestion.deleted_at.is_(None),
            )
        )
        if existing_ind is not None:
            return existing_ind
        ind_row = IndependentCollectedQuestion(
            tenant_type=IntelligenceTenantType.INDEPENDENT,
            student_user_id=student_user_id,
            question_text=question_text,
            mode=mode,
            content_element_ref=_content_ref(
                payload=payload, lecture_id=lecture_id, question_id=question_id
            ),
            topic_id=topic_id,
            lecture_question_id=question_id if mode == CollectionMode.LECTURE else None,
            source_event_id=source_event_id,
            teacher_activity_share=None,
        )
        session.add(ind_row)
        await session.flush()
        logger.info(
            "intelligence_question_collected",
            tenant="independent",
            question_id=question_id,
            mode=mode.value,
        )
        return ind_row

    existing = await session.scalar(
        select(SchoolCollectedQuestion).where(
            SchoolCollectedQuestion.source_event_id == source_event_id,
            SchoolCollectedQuestion.deleted_at.is_(None),
        )
    )
    if existing is not None:
        return existing
    school_row = SchoolCollectedQuestion(
        tenant_type=IntelligenceTenantType.SCHOOL,
        student_user_id=student_user_id,
        question_text=question_text,
        mode=mode,
        content_element_ref=_content_ref(
            payload=payload, lecture_id=lecture_id, question_id=question_id
        ),
        topic_id=topic_id,
        lecture_question_id=question_id if mode == CollectionMode.LECTURE else None,
        source_event_id=source_event_id,
        teacher_activity_share=share,
    )
    session.add(school_row)
    await session.flush()
    logger.info(
        "intelligence_question_collected",
        tenant="school",
        question_id=question_id,
        mode=mode.value,
        teacher_activity_share=share.value if share else None,
    )
    return school_row
