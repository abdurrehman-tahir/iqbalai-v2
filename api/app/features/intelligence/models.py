"""Flow 9 intelligence ORM — T-268 (Flow 9 §3.1 / §3.3 / §3.4 / §11).

Tables live in BOTH ``school`` and ``independent`` schemas.

M-12 ``school.student_questions`` remains the lecture Q&A store. Intelligence
collection uses ``collected_questions`` so Flow 9 never overloads that table.
School collection rows may link back to a lecture ask via ``lecture_question_id``.
Independent has no M-12 lecture-question table, so the same column is stored
without a cross-schema FK.

``question_bank`` is the tenant + curriculum scoped, deduplicated bank.
``student_question_queue`` is the unified delivery queue (ARCH §4.10 ``context``).
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import AuditMixin, Base, SoftDeleteMixin, _uuid7


class IntelligenceTenantType(StrEnum):
    SCHOOL = "school"
    INDEPENDENT = "independent"


class CollectionMode(StrEnum):
    """Question origin mode (#42)."""

    LECTURE = "lecture"
    REFERENCE_SELF_STUDY = "reference_self_study"


class CollectionClassification(StrEnum):
    """Misconception vs knowledge-gap; unclassified until T-271 tags the row."""

    MISCONCEPTION = "misconception"
    KNOWLEDGE_GAP = "knowledge_gap"
    UNCLASSIFIED = "unclassified"


class CollectionTeacherShare(StrEnum):
    """#72 stamp copied onto school collection rows (T-270)."""

    SHARE = "share"
    PRIVATE = "private"


class QuestionBankSource(StrEnum):
    """Bank ingest origin (#74)."""

    QUIZ = "quiz"
    COLLECTED = "collected"
    GENERATED = "generated"


class QuestionBankDifficulty(StrEnum):
    """Difficulty aligned with M-11 quiz_questions so diagnostics can draw from the bank."""

    FOUNDATIONAL = "foundational"
    CONCEPTUAL = "conceptual"
    APPLIED = "applied"
    GRADE_DEFAULT = "grade_default"


class BloomLevel(StrEnum):
    """Bloom's six levels (#75). Null on the row until tagging runs."""

    REMEMBER = "remember"
    UNDERSTAND = "understand"
    APPLY = "apply"
    ANALYSE = "analyse"
    EVALUATE = "evaluate"
    CREATE = "create"


class QueueReason(StrEnum):
    """Unified-queue source (#76). Priority is derived from this value."""

    GAP = "gap"
    REPEAT = "repeat"
    SPACED = "spaced"
    DAILY = "daily"


def _enum(enum_cls: type[StrEnum], name: str, schema: str) -> SAEnum:
    return SAEnum(
        enum_cls,
        name=name,
        schema=schema,
        values_callable=lambda items: [item.value for item in items],
        native_enum=True,
        create_type=False,
    )


# ---------------------------------------------------------------------------
# School schema
# ---------------------------------------------------------------------------


class SchoolCollectedQuestion(AuditMixin, SoftDeleteMixin, Base):
    """Intelligence collection of a student question (lecture or self-study)."""

    __tablename__ = "collected_questions"
    __table_args__ = (
        Index("ix_collected_questions_student_user_id", "student_user_id"),
        Index("ix_collected_questions_lecture_question_id", "lecture_question_id"),
        Index("ix_collected_questions_topic_id", "topic_id"),
        Index("ix_collected_questions_mode", "mode"),
        Index(
            "uq_collected_questions_source_event_id",
            "source_event_id",
            unique=True,
        ),
        {"schema": "school"},
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid7)
    tenant_type: Mapped[IntelligenceTenantType] = mapped_column(
        _enum(IntelligenceTenantType, "collected_questions_tenant_type_enum", "school"),
        nullable=False,
        default=IntelligenceTenantType.SCHOOL,
    )
    student_user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("school.users.id", ondelete="CASCADE"),
        nullable=False,
    )
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    mode: Mapped[CollectionMode] = mapped_column(
        _enum(CollectionMode, "collected_questions_mode_enum", "school"),
        nullable=False,
    )
    content_element_ref: Mapped[str] = mapped_column(String(255), nullable=False)
    topic_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    classification: Mapped[CollectionClassification] = mapped_column(
        _enum(CollectionClassification, "collected_questions_classification_enum", "school"),
        nullable=False,
        default=CollectionClassification.UNCLASSIFIED,
    )
    # SET NULL: the collected row stays if the M-12 lecture ask is hard-deleted.
    lecture_question_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("school.student_questions.id", ondelete="SET NULL"),
        nullable=True,
    )
    source_event_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    teacher_activity_share: Mapped[CollectionTeacherShare | None] = mapped_column(
        _enum(
            CollectionTeacherShare,
            "collected_questions_teacher_share_enum",
            "school",
        ),
        nullable=True,
    )
    classifier_prompt_version: Mapped[str | None] = mapped_column(String(64), nullable=True)

    def __init__(self, **kwargs: object) -> None:
        if "id" not in kwargs:
            kwargs["id"] = _uuid7()
        if "tenant_type" not in kwargs:
            kwargs["tenant_type"] = IntelligenceTenantType.SCHOOL
        if "classification" not in kwargs:
            kwargs["classification"] = CollectionClassification.UNCLASSIFIED
        super().__init__(**kwargs)


class SchoolQuestionBankItem(AuditMixin, SoftDeleteMixin, Base):
    """One deduplicated bank question, scoped to tenant + curriculum."""

    __tablename__ = "question_bank"
    __table_args__ = (
        UniqueConstraint(
            "tenant_scope",
            "content_hash",
            name="question_bank_scope_content_hash_uq",
        ),
        Index("ix_question_bank_tenant_scope", "tenant_scope"),
        Index("ix_question_bank_topic_id", "topic_id"),
        Index("ix_question_bank_source", "source"),
        {"schema": "school"},
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid7)
    tenant_type: Mapped[IntelligenceTenantType] = mapped_column(
        _enum(IntelligenceTenantType, "question_bank_tenant_type_enum", "school"),
        nullable=False,
        default=IntelligenceTenantType.SCHOOL,
    )
    tenant_scope: Mapped[str] = mapped_column(String(128), nullable=False)
    topic_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    difficulty: Mapped[QuestionBankDifficulty] = mapped_column(
        _enum(QuestionBankDifficulty, "question_bank_difficulty_enum", "school"),
        nullable=False,
        default=QuestionBankDifficulty.GRADE_DEFAULT,
    )
    bloom_level: Mapped[BloomLevel | None] = mapped_column(
        _enum(BloomLevel, "question_bank_bloom_level_enum", "school"),
        nullable=True,
    )
    source: Mapped[QuestionBankSource] = mapped_column(
        _enum(QuestionBankSource, "question_bank_source_enum", "school"),
        nullable=False,
    )
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    answer_jsonb: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    embedding_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    source_ref: Mapped[str | None] = mapped_column(String(36), nullable=True)

    def __init__(self, **kwargs: object) -> None:
        if "id" not in kwargs:
            kwargs["id"] = _uuid7()
        if "tenant_type" not in kwargs:
            kwargs["tenant_type"] = IntelligenceTenantType.SCHOOL
        if "difficulty" not in kwargs:
            kwargs["difficulty"] = QuestionBankDifficulty.GRADE_DEFAULT
        if "answer_jsonb" not in kwargs:
            kwargs["answer_jsonb"] = {}
        super().__init__(**kwargs)


class SchoolStudentQuestionQueueItem(AuditMixin, SoftDeleteMixin, Base):
    """One scheduled delivery slot on the unified student question queue."""

    __tablename__ = "student_question_queue"
    __table_args__ = (
        CheckConstraint("priority BETWEEN 1 AND 4", name="student_question_queue_priority_check"),
        UniqueConstraint(
            "student_user_id",
            "question_id",
            "reason",
            name="student_question_queue_student_question_reason_uq",
        ),
        Index("ix_student_question_queue_student_user_id", "student_user_id"),
        Index("ix_student_question_queue_question_id", "question_id"),
        Index(
            "ix_student_question_queue_student_scheduled_priority",
            "student_user_id",
            "scheduled_for",
            "priority",
        ),
        {"schema": "school"},
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid7)
    student_user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("school.users.id", ondelete="CASCADE"),
        nullable=False,
    )
    question_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("school.question_bank.id", ondelete="CASCADE"),
        nullable=False,
    )
    scheduled_for: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    priority: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[QueueReason] = mapped_column(
        _enum(QueueReason, "student_question_queue_reason_enum", "school"),
        nullable=False,
    )
    context: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)

    def __init__(self, **kwargs: object) -> None:
        if "id" not in kwargs:
            kwargs["id"] = _uuid7()
        if "context" not in kwargs:
            kwargs["context"] = {}
        super().__init__(**kwargs)


# ---------------------------------------------------------------------------
# Independent schema
# ---------------------------------------------------------------------------


class IndependentCollectedQuestion(AuditMixin, SoftDeleteMixin, Base):
    """Independent-schema collection store. No FK to school lecture questions."""

    __tablename__ = "collected_questions"
    __table_args__ = (
        Index("ix_collected_questions_student_user_id", "student_user_id"),
        Index("ix_collected_questions_lecture_question_id", "lecture_question_id"),
        Index("ix_collected_questions_topic_id", "topic_id"),
        Index("ix_collected_questions_mode", "mode"),
        Index(
            "uq_ind_collected_questions_source_event_id",
            "source_event_id",
            unique=True,
        ),
        {"schema": "independent"},
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid7)
    tenant_type: Mapped[IntelligenceTenantType] = mapped_column(
        _enum(IntelligenceTenantType, "collected_questions_tenant_type_enum", "independent"),
        nullable=False,
        default=IntelligenceTenantType.INDEPENDENT,
    )
    student_user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("independent.users.id", ondelete="CASCADE"),
        nullable=False,
    )
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    mode: Mapped[CollectionMode] = mapped_column(
        _enum(CollectionMode, "collected_questions_mode_enum", "independent"),
        nullable=False,
    )
    content_element_ref: Mapped[str] = mapped_column(String(255), nullable=False)
    topic_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    classification: Mapped[CollectionClassification] = mapped_column(
        _enum(
            CollectionClassification,
            "collected_questions_classification_enum",
            "independent",
        ),
        nullable=False,
        default=CollectionClassification.UNCLASSIFIED,
    )
    # Independent has no M-12 ``student_questions`` table; keep the id when known.
    lecture_question_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    source_event_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    teacher_activity_share: Mapped[CollectionTeacherShare | None] = mapped_column(
        _enum(
            CollectionTeacherShare,
            "collected_questions_teacher_share_enum",
            "independent",
        ),
        nullable=True,
    )
    classifier_prompt_version: Mapped[str | None] = mapped_column(String(64), nullable=True)

    def __init__(self, **kwargs: object) -> None:
        if "id" not in kwargs:
            kwargs["id"] = _uuid7()
        if "tenant_type" not in kwargs:
            kwargs["tenant_type"] = IntelligenceTenantType.INDEPENDENT
        if "classification" not in kwargs:
            kwargs["classification"] = CollectionClassification.UNCLASSIFIED
        super().__init__(**kwargs)


class IndependentQuestionBankItem(AuditMixin, SoftDeleteMixin, Base):
    """Independent-schema question bank (same shape as school)."""

    __tablename__ = "question_bank"
    __table_args__ = (
        UniqueConstraint(
            "tenant_scope",
            "content_hash",
            name="question_bank_scope_content_hash_uq",
        ),
        Index("ix_question_bank_tenant_scope", "tenant_scope"),
        Index("ix_question_bank_topic_id", "topic_id"),
        Index("ix_question_bank_source", "source"),
        {"schema": "independent"},
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid7)
    tenant_type: Mapped[IntelligenceTenantType] = mapped_column(
        _enum(IntelligenceTenantType, "question_bank_tenant_type_enum", "independent"),
        nullable=False,
        default=IntelligenceTenantType.INDEPENDENT,
    )
    tenant_scope: Mapped[str] = mapped_column(String(128), nullable=False)
    topic_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    difficulty: Mapped[QuestionBankDifficulty] = mapped_column(
        _enum(QuestionBankDifficulty, "question_bank_difficulty_enum", "independent"),
        nullable=False,
        default=QuestionBankDifficulty.GRADE_DEFAULT,
    )
    bloom_level: Mapped[BloomLevel | None] = mapped_column(
        _enum(BloomLevel, "question_bank_bloom_level_enum", "independent"),
        nullable=True,
    )
    source: Mapped[QuestionBankSource] = mapped_column(
        _enum(QuestionBankSource, "question_bank_source_enum", "independent"),
        nullable=False,
    )
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    answer_jsonb: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    embedding_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    source_ref: Mapped[str | None] = mapped_column(String(36), nullable=True)

    def __init__(self, **kwargs: object) -> None:
        if "id" not in kwargs:
            kwargs["id"] = _uuid7()
        if "tenant_type" not in kwargs:
            kwargs["tenant_type"] = IntelligenceTenantType.INDEPENDENT
        if "difficulty" not in kwargs:
            kwargs["difficulty"] = QuestionBankDifficulty.GRADE_DEFAULT
        if "answer_jsonb" not in kwargs:
            kwargs["answer_jsonb"] = {}
        super().__init__(**kwargs)


class IndependentStudentQuestionQueueItem(AuditMixin, SoftDeleteMixin, Base):
    """Independent-schema unified queue row."""

    __tablename__ = "student_question_queue"
    __table_args__ = (
        CheckConstraint("priority BETWEEN 1 AND 4", name="student_question_queue_priority_check"),
        UniqueConstraint(
            "student_user_id",
            "question_id",
            "reason",
            name="student_question_queue_student_question_reason_uq",
        ),
        Index("ix_student_question_queue_student_user_id", "student_user_id"),
        Index("ix_student_question_queue_question_id", "question_id"),
        Index(
            "ix_student_question_queue_student_scheduled_priority",
            "student_user_id",
            "scheduled_for",
            "priority",
        ),
        {"schema": "independent"},
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid7)
    student_user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("independent.users.id", ondelete="CASCADE"),
        nullable=False,
    )
    question_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("independent.question_bank.id", ondelete="CASCADE"),
        nullable=False,
    )
    scheduled_for: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    priority: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[QueueReason] = mapped_column(
        _enum(QueueReason, "student_question_queue_reason_enum", "independent"),
        nullable=False,
    )
    context: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)

    def __init__(self, **kwargs: object) -> None:
        if "id" not in kwargs:
            kwargs["id"] = _uuid7()
        if "context" not in kwargs:
            kwargs["context"] = {}
        super().__init__(**kwargs)
