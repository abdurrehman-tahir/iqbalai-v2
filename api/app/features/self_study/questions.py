"""Self-study question persist ORM — T-269 (Flow 8 §3.11 / Flow 9 §3.1).

Source rows for self-study asks. T-270 copies them into ``collected_questions``.
Tables live in BOTH ``school`` and ``independent`` schemas.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, ForeignKey, Index, String, Text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import AuditMixin, Base, _uuid7
from app.features.self_study.models import SelfStudyTenantType, _tenant_type_enum


class SelfStudyQuestionMode(StrEnum):
    """Collection mode for a self-study ask (always reference_self_study)."""

    REFERENCE_SELF_STUDY = "reference_self_study"


def _question_mode_enum(schema: str) -> SAEnum:
    return SAEnum(
        SelfStudyQuestionMode,
        name="self_study_questions_mode_enum",
        schema=schema,
        values_callable=lambda items: [item.value for item in items],
        native_enum=True,
        create_type=False,
    )


class SchoolSelfStudyQuestion(AuditMixin, Base):
    """One self-study ask persisted for a school student session."""

    __tablename__ = "self_study_questions"
    __table_args__ = (
        Index("ix_self_study_questions_student_user_id", "student_user_id"),
        Index("ix_self_study_questions_session_id", "session_id"),
        Index("ix_self_study_questions_material_id", "material_id"),
        {"schema": "school"},
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid7)
    tenant_type: Mapped[SelfStudyTenantType] = mapped_column(
        _tenant_type_enum("school"),
        nullable=False,
        default=SelfStudyTenantType.SCHOOL,
    )
    student_user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("school.users.id", ondelete="CASCADE"),
        nullable=False,
    )
    session_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("school.self_study_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    material_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    topic_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    mode: Mapped[SelfStudyQuestionMode] = mapped_column(
        _question_mode_enum("school"),
        nullable=False,
        default=SelfStudyQuestionMode.REFERENCE_SELF_STUDY,
    )
    content_element_ref: Mapped[str] = mapped_column(String(255), nullable=False)
    asked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    def __init__(self, **kwargs: object) -> None:
        if "id" not in kwargs:
            kwargs["id"] = _uuid7()
        if "tenant_type" not in kwargs:
            kwargs["tenant_type"] = SelfStudyTenantType.SCHOOL
        if "mode" not in kwargs:
            kwargs["mode"] = SelfStudyQuestionMode.REFERENCE_SELF_STUDY
        super().__init__(**kwargs)


class IndependentSelfStudyQuestion(AuditMixin, Base):
    """One self-study ask persisted for an independent student session."""

    __tablename__ = "self_study_questions"
    __table_args__ = (
        Index("ix_ind_self_study_questions_student_user_id", "student_user_id"),
        Index("ix_ind_self_study_questions_session_id", "session_id"),
        Index("ix_ind_self_study_questions_material_id", "material_id"),
        {"schema": "independent"},
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid7)
    tenant_type: Mapped[SelfStudyTenantType] = mapped_column(
        _tenant_type_enum("independent"),
        nullable=False,
        default=SelfStudyTenantType.INDEPENDENT,
    )
    student_user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("independent.users.id", ondelete="CASCADE"),
        nullable=False,
    )
    session_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("independent.self_study_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    material_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    topic_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    mode: Mapped[SelfStudyQuestionMode] = mapped_column(
        _question_mode_enum("independent"),
        nullable=False,
        default=SelfStudyQuestionMode.REFERENCE_SELF_STUDY,
    )
    content_element_ref: Mapped[str] = mapped_column(String(255), nullable=False)
    asked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    def __init__(self, **kwargs: object) -> None:
        if "id" not in kwargs:
            kwargs["id"] = _uuid7()
        if "tenant_type" not in kwargs:
            kwargs["tenant_type"] = SelfStudyTenantType.INDEPENDENT
        if "mode" not in kwargs:
            kwargs["mode"] = SelfStudyQuestionMode.REFERENCE_SELF_STUDY
        super().__init__(**kwargs)
