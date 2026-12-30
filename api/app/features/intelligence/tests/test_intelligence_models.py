"""T-268 — intelligence schema model + migration tests (offline metadata)."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest
from pydantic import ValidationError
from sqlalchemy import CheckConstraint, Table, UniqueConstraint
from sqlalchemy import Enum as SAEnum

from app.db.base import Base
from app.features.intelligence import models as intelligence_models
from app.features.intelligence.models import (
    BloomLevel,
    CollectionClassification,
    CollectionMode,
    IndependentCollectedQuestion,
    IndependentQuestionBankItem,
    IndependentStudentQuestionQueueItem,
    IntelligenceTenantType,
    QuestionBankDifficulty,
    QuestionBankSource,
    QueueReason,
    SchoolCollectedQuestion,
    SchoolQuestionBankItem,
    SchoolStudentQuestionQueueItem,
)
from app.features.intelligence.schemas import QuestionBankAnswerPayload, QueueContext
from app.features.student_questions.models import SchoolStudentQuestion

_ROOT = Path(__file__).resolve().parents[4]
_SCHOOL = {
    "collected": _ROOT / "alembic" / "versions" / "school" / "0088_collected_questions.py",
    "bank": _ROOT / "alembic" / "versions" / "school" / "0089_question_bank.py",
    "queue": _ROOT / "alembic" / "versions" / "school" / "0090_student_question_queue.py",
}
_INDEPENDENT = {
    "collected": _ROOT / "alembic" / "versions" / "independent" / "0025_collected_questions.py",
    "bank": _ROOT / "alembic" / "versions" / "independent" / "0026_question_bank.py",
    "queue": _ROOT / "alembic" / "versions" / "independent" / "0027_student_question_queue.py",
}

_TABLES = ("collected_questions", "question_bank", "student_question_queue")


def test_intelligence_tables_registered_in_both_schemas() -> None:
    assert intelligence_models is not None
    for schema in ("school", "independent"):
        for name in _TABLES:
            key = f"{schema}.{name}"
            assert key in Base.metadata.tables, f"missing table {key}"


def test_m12_student_questions_stays_school_lecture_store() -> None:
    """Acceptance: M-12 table unchanged in purpose; collection is a separate table."""
    assert "school.student_questions" in Base.metadata.tables
    assert "independent.student_questions" not in Base.metadata.tables
    lecture_cols = {c.name for c in Base.metadata.tables["school.student_questions"].columns}
    assert "lecture_id" in lecture_cols
    assert "session_id" in lecture_cols
    collected_cols = {c.name for c in Base.metadata.tables["school.collected_questions"].columns}
    assert "teacher_activity_share" in collected_cols
    assert "source_event_id" in collected_cols
    assert "lecture_id" not in collected_cols
    assert "mode" in collected_cols
    assert "content_element_ref" in collected_cols
    assert SchoolStudentQuestion.__tablename__ == "student_questions"


def test_no_cross_schema_table_bleed() -> None:
    school_only_m12 = "school.student_questions"
    assert school_only_m12 in Base.metadata.tables
    assert "independent.student_questions" not in Base.metadata.tables
    for name in _TABLES:
        school = Base.metadata.tables[f"school.{name}"]
        independent = Base.metadata.tables[f"independent.{name}"]
        assert school.schema == "school"
        assert independent.schema == "independent"
        school_targets = {fk.target_fullname for fk in school.foreign_keys}
        independent_targets = {fk.target_fullname for fk in independent.foreign_keys}
        assert all(t.startswith("school.") for t in school_targets)
        assert all(t.startswith("independent.") for t in independent_targets)


def test_collected_question_columns_and_enums() -> None:
    table = Base.metadata.tables["school.collected_questions"]
    assert isinstance(table, Table)
    cols = {c.name for c in table.columns}
    assert {
        "id",
        "tenant_type",
        "student_user_id",
        "question_text",
        "mode",
        "content_element_ref",
        "topic_id",
        "classification",
        "lecture_question_id",
        "source_event_id",
        "created_at",
        "updated_at",
        "deleted_at",
    } <= cols
    mode_col = table.c.mode.type
    assert isinstance(mode_col, SAEnum)
    assert set(mode_col.enums) == {m.value for m in CollectionMode}
    class_col = table.c.classification.type
    assert isinstance(class_col, SAEnum)
    assert set(class_col.enums) == {c.value for c in CollectionClassification}


def test_question_bank_columns_and_enums() -> None:
    table = Base.metadata.tables["school.question_bank"]
    cols = {c.name for c in table.columns}
    assert {
        "tenant_scope",
        "topic_id",
        "difficulty",
        "bloom_level",
        "source",
        "question_text",
        "answer_jsonb",
        "embedding_ref",
        "content_hash",
    } <= cols
    source_col = table.c.source.type
    assert isinstance(source_col, SAEnum)
    assert set(source_col.enums) == {s.value for s in QuestionBankSource}
    bloom_col = table.c.bloom_level.type
    assert isinstance(bloom_col, SAEnum)
    assert set(bloom_col.enums) == {b.value for b in BloomLevel}
    diff_col = table.c.difficulty.type
    assert isinstance(diff_col, SAEnum)
    assert set(diff_col.enums) == {d.value for d in QuestionBankDifficulty}
    uq_names = {c.name for c in table.constraints if isinstance(c, UniqueConstraint)}
    assert "question_bank_scope_content_hash_uq" in uq_names


def test_queue_columns_priority_check_and_reason_enum() -> None:
    table = Base.metadata.tables["school.student_question_queue"]
    cols = {c.name for c in table.columns}
    assert {
        "student_user_id",
        "question_id",
        "scheduled_for",
        "priority",
        "reason",
        "context",
    } <= cols
    reason_col = table.c.reason.type
    assert isinstance(reason_col, SAEnum)
    assert set(reason_col.enums) == {r.value for r in QueueReason}
    checks = {c.name for c in table.constraints if isinstance(c, CheckConstraint)}
    assert "student_question_queue_priority_check" in checks


def test_foreign_keys_declare_ondelete() -> None:
    for table in (
        SchoolCollectedQuestion.__table__,
        SchoolQuestionBankItem.__table__,
        SchoolStudentQuestionQueueItem.__table__,
        IndependentCollectedQuestion.__table__,
        IndependentQuestionBankItem.__table__,
        IndependentStudentQuestionQueueItem.__table__,
    ):
        for fk in table.foreign_keys:
            assert fk.ondelete is not None, f"{table}.{fk.parent} missing ondelete"


def test_school_collection_links_lecture_question() -> None:
    targets = {fk.target_fullname for fk in SchoolCollectedQuestion.__table__.foreign_keys}
    assert "school.student_questions.id" in targets
    independent_targets = {
        fk.target_fullname for fk in IndependentCollectedQuestion.__table__.foreign_keys
    }
    assert "school.student_questions.id" not in independent_targets


def test_row_defaults() -> None:
    collected = SchoolCollectedQuestion(
        student_user_id="stu-1",
        question_text="Why is the sky blue?",
        mode=CollectionMode.LECTURE,
        content_element_ref="para-3",
    )
    assert collected.tenant_type == IntelligenceTenantType.SCHOOL
    assert collected.classification == CollectionClassification.UNCLASSIFIED
    assert collected.id

    bank = SchoolQuestionBankItem(
        tenant_scope="school-1",
        source=QuestionBankSource.QUIZ,
        question_text="2+2?",
        content_hash="abc",
    )
    assert bank.difficulty == QuestionBankDifficulty.GRADE_DEFAULT
    assert bank.answer_jsonb == {}
    assert bank.bloom_level is None

    queued = SchoolStudentQuestionQueueItem(
        student_user_id="stu-1",
        question_id="qb-1",
        scheduled_for=datetime.now(timezone.utc),
        priority=1,
        reason=QueueReason.GAP,
    )
    assert queued.context == {}


def test_jsonb_shapes_round_trip() -> None:
    ctx = QueueContext(flashcard_id="fc-1", topic_id="optics")
    assert QueueContext.from_jsonb(ctx.to_jsonb()).flashcard_id == "fc-1"
    payload = QuestionBankAnswerPayload(text="because of scattering", correct_key="b")
    assert QuestionBankAnswerPayload.from_jsonb(payload.to_jsonb()).correct_key == "b"


def test_queue_context_rejects_unknown_keys() -> None:
    with pytest.raises(ValidationError):
        QueueContext.model_validate({"flashcard_id": "fc-1", "extra": "nope"})


def test_school_migrations_chain_from_0087() -> None:
    collected = _SCHOOL["collected"].read_text(encoding="utf-8")
    bank = _SCHOOL["bank"].read_text(encoding="utf-8")
    queue = _SCHOOL["queue"].read_text(encoding="utf-8")
    assert 'revision: str = "school_0088"' in collected
    assert 'down_revision: str = "school_0087"' in collected
    assert "collected_questions" in collected
    assert "student_questions" in collected
    assert "Purpose:" in collected
    assert "Reversible: yes" in collected
    assert 'revision: str = "school_0089"' in bank
    assert 'down_revision: str = "school_0088"' in bank
    assert "question_bank" in bank
    assert 'revision: str = "school_0090"' in queue
    assert 'down_revision: str = "school_0089"' in queue
    assert "student_question_queue" in queue
    assert "def downgrade" in collected
    assert "drop_table" in collected
    assert "drop_table" in bank
    assert "drop_table" in queue


def test_independent_migrations_chain_from_0024() -> None:
    collected = _INDEPENDENT["collected"].read_text(encoding="utf-8")
    bank = _INDEPENDENT["bank"].read_text(encoding="utf-8")
    queue = _INDEPENDENT["queue"].read_text(encoding="utf-8")
    assert 'revision: str = "independent_0025"' in collected
    assert 'down_revision: str = "independent_0024"' in collected
    assert "collected_questions" in collected
    assert "school.student_questions" not in collected
    assert 'revision: str = "independent_0026"' in bank
    assert 'down_revision: str = "independent_0025"' in bank
    assert 'revision: str = "independent_0027"' in queue
    assert 'down_revision: str = "independent_0026"' in queue
    assert "def downgrade" in queue
