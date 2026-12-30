"""Persist self-study questions for school + independent students — T-269."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal, cast

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError, ValidationError
from app.core.tenant import get_tenant_type
from app.features.self_study.events import publish_self_study_question_asked
from app.features.self_study.privacy import current_teacher_share_stamp
from app.features.self_study.questions import (
    IndependentSelfStudyQuestion,
    SchoolSelfStudyQuestion,
    SelfStudyQuestionMode,
)
from app.features.self_study.schemas import SelfStudyQuestionCreate, SelfStudyQuestionRead
from app.features.self_study.session_service import SelfStudySessionService
from app.features.self_study.sessions import (
    IndependentSelfStudySession,
    SchoolSelfStudySession,
    SelfStudySessionStatus,
)

logger = structlog.get_logger(__name__)


class SelfStudyQuestionService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._sessions = SelfStudySessionService(session)

    def _content_ref(
        self,
        *,
        payload: SelfStudyQuestionCreate,
        material_id: str | None,
        session_id: str,
    ) -> str:
        if payload.content_element_ref:
            return payload.content_element_ref
        if material_id:
            return f"material:{material_id}"
        return f"session:{session_id}"

    def _to_read(
        self,
        row: SchoolSelfStudyQuestion | IndependentSelfStudyQuestion,
        tenant_type: Literal["school", "independent"],
    ) -> SelfStudyQuestionRead:
        return SelfStudyQuestionRead(
            id=row.id,
            tenant_type=tenant_type,
            student_user_id=row.student_user_id,
            session_id=row.session_id,
            material_id=row.material_id,
            topic_id=row.topic_id,
            question_text=row.question_text,
            mode=cast(Literal["reference_self_study"], row.mode.value),
            content_element_ref=row.content_element_ref,
            asked_at=row.asked_at.isoformat(),
        )

    async def create_question(
        self,
        session_id: str,
        payload: SelfStudyQuestionCreate,
        claims: dict[str, object],
    ) -> SelfStudyQuestionRead:
        text = payload.question_text.strip()
        if not text:
            raise ValidationError("Question text is required")
        tenant = get_tenant_type(claims)
        now = datetime.now(timezone.utc)

        if tenant == "independent":
            ind_user = await self._sessions._require_independent_student(claims)
            study = await self._session.get(IndependentSelfStudySession, session_id)
            if (
                study is None
                or study.student_user_id != ind_user.id
                or study.status != SelfStudySessionStatus.ACTIVE
            ):
                raise NotFoundError("Session not found")
            ind_question = IndependentSelfStudyQuestion(
                student_user_id=ind_user.id,
                session_id=study.id,
                material_id=study.material_id,
                topic_id=payload.topic_id,
                question_text=text,
                mode=SelfStudyQuestionMode.REFERENCE_SELF_STUDY,
                content_element_ref=self._content_ref(
                    payload=payload,
                    material_id=study.material_id,
                    session_id=study.id,
                ),
                asked_at=now,
            )
            self._session.add(ind_question)
            await self._session.commit()
            await self._session.refresh(ind_question)
            event_payload = {
                "question_id": ind_question.id,
                "student_user_id": ind_user.id,
                "session_id": study.id,
                "tenant_type": "independent",
                "mode": "self_study",
                "collection_mode": "reference_self_study",
                "question_text": ind_question.question_text,
                "content_element_ref": ind_question.content_element_ref,
                "material_id": ind_question.material_id,
                "topic_id": ind_question.topic_id,
                "school_id": "",
                "teacher_share": None,
            }
            await publish_self_study_question_asked(payload=event_payload)
            logger.info(
                "self_study_question_persisted",
                tenant="independent",
                question_id=ind_question.id,
            )
            return self._to_read(ind_question, "independent")

        school_user = await self._sessions._require_school_student(claims)
        school_study = await self._session.get(SchoolSelfStudySession, session_id)
        if (
            school_study is None
            or school_study.student_user_id != school_user.id
            or school_study.status != SelfStudySessionStatus.ACTIVE
        ):
            raise NotFoundError("Session not found")
        school_question = SchoolSelfStudyQuestion(
            student_user_id=school_user.id,
            session_id=school_study.id,
            material_id=school_study.material_id,
            topic_id=payload.topic_id,
            question_text=text,
            mode=SelfStudyQuestionMode.REFERENCE_SELF_STUDY,
            content_element_ref=self._content_ref(
                payload=payload,
                material_id=school_study.material_id,
                session_id=school_study.id,
            ),
            asked_at=now,
        )
        self._session.add(school_question)
        await self._session.commit()
        await self._session.refresh(school_question)
        share = await current_teacher_share_stamp(
            self._session, claims, student_user_id=school_user.id
        )
        school_event = {
            "question_id": school_question.id,
            "student_user_id": school_user.id,
            "session_id": school_study.id,
            "tenant_type": "school",
            "mode": "self_study",
            "collection_mode": "reference_self_study",
            "question_text": school_question.question_text,
            "content_element_ref": school_question.content_element_ref,
            "material_id": school_question.material_id,
            "topic_id": school_question.topic_id,
            "school_id": school_user.school_id or "",
            "teacher_share": share,
        }
        await publish_self_study_question_asked(payload=school_event)
        logger.info(
            "self_study_question_persisted",
            tenant="school",
            question_id=school_question.id,
        )
        return self._to_read(school_question, "school")
