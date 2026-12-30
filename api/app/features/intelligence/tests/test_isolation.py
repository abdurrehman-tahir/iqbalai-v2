"""T-276 — cross-tenant denial + #72 private collection."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from app.features.intelligence.isolation import (
    list_bank_for_scope,
    list_collected_for_student,
    list_queue_for_student,
    teacher_facing_collection,
)
from app.features.intelligence.models import (
    CollectionMode,
    CollectionTeacherShare,
    IndependentCollectedQuestion,
    IndependentQuestionBankItem,
    IntelligenceTenantType,
    QueueReason,
    SchoolCollectedQuestion,
    SchoolQuestionBankItem,
    SchoolStudentQuestionQueueItem,
)


def _sql(stmt: object) -> str:
    compile = getattr(stmt, "compile", None)
    if callable(compile):
        try:
            return str(compile(compile_kwargs={"literal_binds": True}))
        except Exception:
            return str(stmt)
    return str(stmt)


class _Store:
    def __init__(self, rows: list[object]) -> None:
        self.rows = rows


def _session(store: _Store) -> AsyncMock:
    session = AsyncMock()

    async def _scalars(stmt: object) -> object:
        compiled = _sql(stmt)

        class _R:
            def all(self) -> list[object]:
                matched: list[object] = []
                for row in store.rows:
                    table = getattr(row, "__tablename__", "")
                    schema = getattr(getattr(row, "__table__", None), "schema", "")
                    if table and table not in compiled and schema and schema not in compiled:
                        continue
                    if "independent" in compiled and schema == "school":
                        continue
                    if "school" in compiled and schema == "independent":
                        continue
                    scope = getattr(row, "tenant_scope", None)
                    student = getattr(row, "student_user_id", None)
                    if scope is not None and str(scope) not in compiled:
                        continue
                    if student is not None and str(student) not in compiled:
                        continue
                    matched.append(row)
                return matched

        return _R()

    session.scalars = _scalars
    return session


def _school_collected(
    student: str, share: CollectionTeacherShare, text: str
) -> SchoolCollectedQuestion:
    return SchoolCollectedQuestion(
        id=f"cq-{student}-{share.value}",
        tenant_type=IntelligenceTenantType.SCHOOL,
        student_user_id=student,
        question_text=text,
        mode=CollectionMode.LECTURE,
        content_element_ref="lecture:l1",
        teacher_activity_share=share,
    )


def _school_bank(scope: str, item_id: str) -> SchoolQuestionBankItem:
    return SchoolQuestionBankItem(
        id=item_id,
        tenant_type=IntelligenceTenantType.SCHOOL,
        tenant_scope=scope,
        question_text=f"{scope} item",
        content_hash=item_id,
        source="quiz",
    )


@pytest.mark.asyncio
async def test_school_a_student_cannot_read_school_b_collection() -> None:
    store = _Store(
        [
            _school_collected("stu-a", CollectionTeacherShare.SHARE, "A asks"),
            _school_collected("stu-b", CollectionTeacherShare.SHARE, "B asks"),
        ]
    )
    rows = await list_collected_for_student(
        _session(store), tenant_type="school", student_user_id="stu-a"
    )
    assert [row.student_user_id for row in rows] == ["stu-a"]


@pytest.mark.asyncio
async def test_school_a_cannot_read_school_b_bank() -> None:
    store = _Store([_school_bank("school-a", "qb-a"), _school_bank("school-b", "qb-b")])
    rows = await list_bank_for_scope(_session(store), tenant_type="school", tenant_scope="school-a")
    assert [row.id for row in rows] == ["qb-a"]


@pytest.mark.asyncio
async def test_school_a_cannot_read_school_b_queue() -> None:
    store = _Store(
        [
            SchoolStudentQuestionQueueItem(
                id="q-a",
                student_user_id="stu-a",
                question_id="qb-a",
                scheduled_for=__import__("datetime").datetime.now(
                    __import__("datetime").timezone.utc
                ),
                priority=3,
                reason=QueueReason.SPACED,
            ),
            SchoolStudentQuestionQueueItem(
                id="q-b",
                student_user_id="stu-b",
                question_id="qb-b",
                scheduled_for=__import__("datetime").datetime.now(
                    __import__("datetime").timezone.utc
                ),
                priority=1,
                reason=QueueReason.GAP,
            ),
        ]
    )
    rows = await list_queue_for_student(
        _session(store), tenant_type="school", student_user_id="stu-a"
    )
    assert [row.id for row in rows] == ["q-a"]


@pytest.mark.asyncio
async def test_independent_cannot_read_school_bank() -> None:
    store = _Store(
        [
            _school_bank("school-a", "qb-a"),
            IndependentQuestionBankItem(
                id="qb-ind",
                tenant_type=IntelligenceTenantType.INDEPENDENT,
                tenant_scope="ind-1",
                question_text="ind item",
                content_hash="ind",
                source="quiz",
            ),
        ]
    )
    rows = await list_bank_for_scope(
        _session(store), tenant_type="independent", tenant_scope="ind-1"
    )
    assert [row.id for row in rows] == ["qb-ind"]
    assert all(isinstance(row, IndependentQuestionBankItem) for row in rows)


def test_private_72_hidden_from_teacher_facing_collection() -> None:
    shared = _school_collected("stu-a", CollectionTeacherShare.SHARE, "shared")
    private = _school_collected("stu-a", CollectionTeacherShare.PRIVATE, "private")
    visible = teacher_facing_collection([shared, private], tenant_type="school")
    assert [row.question_text for row in visible] == ["shared"]


def test_independent_collection_has_no_teacher_visibility() -> None:
    row = IndependentCollectedQuestion(
        id="cq-ind",
        tenant_type=IntelligenceTenantType.INDEPENDENT,
        student_user_id="ind-1",
        question_text="independent ask",
        mode=CollectionMode.REFERENCE_SELF_STUDY,
        content_element_ref="session:s1",
    )
    assert teacher_facing_collection([row], tenant_type="independent") == []
