"""Promotion Pydantic schemas — T-250 (HTTP arrives in T-251+)."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.features.promotions.models import GradePromotionRequestStatus


class GradePromotionRequestCreate(BaseModel):
    """Body for POST /grades/{grade_id}/promotion-requests (T-251)."""

    initiating_grade_id: str
    exclusion_list: list[str] = Field(default_factory=list)
    # Optional preview fields — target Grade may be created at execute time.
    target_grade_name: str | None = None
    target_academic_session: str | None = None


class PromotionRosterStudentRead(BaseModel):
    student_user_id: str
    display_name: str
    email: str
    section_id: str | None = None


class GradePromotionRejectRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=2000)


class GradePromotionRequestRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str
    initiating_grade_id: str
    target_grade_id: str | None = None
    initiated_by_user_id: str
    approved_by_user_id: str | None = None
    exclusion_list: list[str]
    status: GradePromotionRequestStatus
    requested_at: datetime
    approved_at: datetime | None = None
    executed_at: datetime | None = None
    rejection_reason: str | None = None
    failure_reason: str | None = None
    retry_count: int
