"""Tenant isolation + #72 teacher-visibility guards — T-276.

Collection, bank, and queue reads stay inside the caller's tenant schema and
scope. Independent students have no teacher visibility. A school student with
#72=No is omitted from teacher-facing collection reads.
"""

from __future__ import annotations

from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.intelligence.models import (
    CollectionTeacherShare,
    IndependentCollectedQuestion,
    IndependentQuestionBankItem,
    IndependentStudentQuestionQueueItem,
    SchoolCollectedQuestion,
    SchoolQuestionBankItem,
    SchoolStudentQuestionQueueItem,
)

CollectedRow = SchoolCollectedQuestion | IndependentCollectedQuestion
BankRow = SchoolQuestionBankItem | IndependentQuestionBankItem
QueueRow = SchoolStudentQuestionQueueItem | IndependentStudentQuestionQueueItem


def teacher_facing_collection(
    rows: list[CollectedRow],
    *,
    tenant_type: Literal["school", "independent"],
) -> list[CollectedRow]:
    """Teacher-visible collection. Independent has none; #72 private is hidden."""
    if tenant_type != "school":
        return []
    visible: list[CollectedRow] = []
    for row in rows:
        share = getattr(row, "teacher_activity_share", None)
        if share == CollectionTeacherShare.SHARE:
            visible.append(row)
    return visible


async def list_collected_for_student(
    session: AsyncSession,
    *,
    tenant_type: Literal["school", "independent"],
    student_user_id: str,
) -> list[CollectedRow]:
    if tenant_type == "independent":
        ind = await session.scalars(
            select(IndependentCollectedQuestion).where(
                IndependentCollectedQuestion.student_user_id == student_user_id,
                IndependentCollectedQuestion.deleted_at.is_(None),
            )
        )
        return list(ind.all())
    school = await session.scalars(
        select(SchoolCollectedQuestion).where(
            SchoolCollectedQuestion.student_user_id == student_user_id,
            SchoolCollectedQuestion.deleted_at.is_(None),
        )
    )
    return list(school.all())


async def list_bank_for_scope(
    session: AsyncSession,
    *,
    tenant_type: Literal["school", "independent"],
    tenant_scope: str,
) -> list[BankRow]:
    if tenant_type == "independent":
        ind = await session.scalars(
            select(IndependentQuestionBankItem).where(
                IndependentQuestionBankItem.tenant_scope == tenant_scope,
                IndependentQuestionBankItem.deleted_at.is_(None),
            )
        )
        return list(ind.all())
    school = await session.scalars(
        select(SchoolQuestionBankItem).where(
            SchoolQuestionBankItem.tenant_scope == tenant_scope,
            SchoolQuestionBankItem.deleted_at.is_(None),
        )
    )
    return list(school.all())


async def list_queue_for_student(
    session: AsyncSession,
    *,
    tenant_type: Literal["school", "independent"],
    student_user_id: str,
) -> list[QueueRow]:
    if tenant_type == "independent":
        ind = await session.scalars(
            select(IndependentStudentQuestionQueueItem).where(
                IndependentStudentQuestionQueueItem.student_user_id == student_user_id,
                IndependentStudentQuestionQueueItem.deleted_at.is_(None),
            )
        )
        return list(ind.all())
    school = await session.scalars(
        select(SchoolStudentQuestionQueueItem).where(
            SchoolStudentQuestionQueueItem.student_user_id == student_user_id,
            SchoolStudentQuestionQueueItem.deleted_at.is_(None),
        )
    )
    return list(school.all())
