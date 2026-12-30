"""Question bank list API — T-272."""

from __future__ import annotations

from typing import Any, Literal, cast

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db, require_role
from app.core.exceptions import NotFoundError, PermissionDeniedError
from app.core.responses import SuccessEnvelope, success
from app.core.tenant import get_tenant_type
from app.features.independent_users.repository import IndependentUserRepository
from app.features.intelligence.bank import bank_item_to_dict, list_bank_items
from app.features.intelligence.queue import bank_prompt, next_due_item
from app.features.intelligence.schemas import (
    QuestionBankItemRead,
    QuestionBankListRead,
    QuestionQueueItemRead,
    QuestionQueueNextRead,
)
from app.features.users.models import UserRole
from app.features.users.repository import UserRepository

router = APIRouter(prefix="/question-bank", tags=["question-bank"])
queue_router = APIRouter(prefix="/students/me/question-queue", tags=["question-queue"])


@router.get(
    "",
    response_model=SuccessEnvelope[QuestionBankListRead],
    operation_id="question_bank_list",
    summary="List tenant-scoped question bank items",
    dependencies=[require_role("teacher")],
)
async def list_question_bank(
    claims: dict[str, object] = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    tenant = get_tenant_type(claims)
    if tenant == "independent":
        user = await IndependentUserRepository(db).get_by_authentik_id(str(claims.get("sub", "")))
        scope = user.id if user is not None else str(claims.get("sub") or "")
    else:
        school_user = await UserRepository(db).get_by_authentik_id(str(claims.get("sub", "")))
        scope = (school_user.school_id if school_user is not None else None) or str(
            claims.get("school_id") or ""
        )
    rows = await list_bank_items(db, tenant_type=tenant, tenant_scope=scope)
    items = [QuestionBankItemRead.model_validate(bank_item_to_dict(row)) for row in rows]
    return success(QuestionBankListRead(items=items).model_dump())


async def _student_user_id(claims: dict[str, object], db: AsyncSession) -> tuple[str, str]:
    tenant = get_tenant_type(claims)
    role = str(claims.get("role", ""))
    sub = str(claims.get("sub", ""))
    if tenant == "independent" or role == "independent_student":
        if role != "independent_student":
            raise PermissionDeniedError("Requires an independent student account")
        user = await IndependentUserRepository(db).get_by_authentik_id(sub)
        if user is None:
            raise NotFoundError("Student not found")
        return user.id, "independent"
    if role != UserRole.STUDENT.value:
        raise PermissionDeniedError("Requires a school student account")
    user_s = await UserRepository(db).get_by_authentik_id(sub)
    if user_s is None or user_s.role != UserRole.STUDENT:
        raise NotFoundError("Student not found")
    return user_s.id, "school"


@queue_router.get(
    "/next",
    response_model=SuccessEnvelope[QuestionQueueNextRead],
    operation_id="student_question_queue_next",
    summary="Highest-priority due item on the unified student question queue",
)
async def get_question_queue_next(
    claims: dict[str, object] = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    student_id, tenant = await _student_user_id(claims, db)
    tenant_kind: Literal["school", "independent"] = (
        "independent" if tenant == "independent" else "school"
    )
    row = await next_due_item(db, tenant_type=tenant_kind, student_user_id=student_id)
    if row is None:
        return success(QuestionQueueNextRead(item=None).model_dump())
    prompt = await bank_prompt(db, row.question_id, tenant_type=tenant_kind)
    item = QuestionQueueItemRead(
        id=row.id,
        student_user_id=row.student_user_id,
        question_id=row.question_id,
        scheduled_for=row.scheduled_for.isoformat(),
        priority=row.priority,
        reason=cast(Literal["gap", "repeat", "spaced", "daily"], row.reason.value),
        context=dict(row.context),
        question_text=prompt,
    )
    return success(QuestionQueueNextRead(item=item).model_dump())
