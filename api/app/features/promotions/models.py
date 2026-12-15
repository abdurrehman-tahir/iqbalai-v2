"""Grade promotion request ORM — T-250 (Flow 2 §3.4 / ARCH §6.21)."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import AuditMixin, Base, SoftDeleteMixin, _uuid7


class GradePromotionRequestStatus(StrEnum):
    """Promotion approval state machine — ARCH §6.21."""

    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTING = "executing"
    EXECUTED = "executed"
    EXPIRED = "expired"
    FAILED = "failed"


class GradePromotionRequest(AuditMixin, SoftDeleteMixin, Base):
    """Coordinator-initiated, School-Admin-approved grade promotion request.

    Sketch columns in Flow 2 §10 are intent only — composed with project mixins
    and school-schema FK conventions used by grades/graduation (T-250).
    """

    __tablename__ = "grade_promotion_requests"
    __table_args__ = (
        Index("ix_grade_promotion_requests_school_id", "school_id"),
        Index("ix_grade_promotion_requests_initiating_grade_id", "initiating_grade_id"),
        Index("ix_grade_promotion_requests_target_grade_id", "target_grade_id"),
        Index("ix_grade_promotion_requests_initiated_by_user_id", "initiated_by_user_id"),
        Index("ix_grade_promotion_requests_approved_by_user_id", "approved_by_user_id"),
        Index("ix_grade_promotion_requests_status", "status"),
        {"schema": "school"},
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid7)
    school_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("school.schools.id", ondelete="RESTRICT"),
        nullable=False,
    )
    initiating_grade_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("school.grades.id", ondelete="RESTRICT"),
        nullable=False,
    )
    # Nullable until execute creates/links the next-session Grade (ARCH §6.21).
    target_grade_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("school.grades.id", ondelete="SET NULL"),
        nullable=True,
    )
    initiated_by_user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("school.users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    approved_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("school.users.id", ondelete="SET NULL"),
        nullable=True,
    )
    exclusion_list: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default="[]",
    )
    status: Mapped[GradePromotionRequestStatus] = mapped_column(
        SAEnum(
            GradePromotionRequestStatus,
            name="grade_promotion_requests_status_enum",
            schema="school",
            values_callable=lambda items: [item.value for item in items],
            native_enum=True,
            create_type=False,
        ),
        nullable=False,
        default=GradePromotionRequestStatus.PENDING_APPROVAL,
        server_default=GradePromotionRequestStatus.PENDING_APPROVAL.value,
    )
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )
    executed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")

    def __init__(self, **kwargs: object) -> None:
        if "id" not in kwargs:
            kwargs["id"] = _uuid7()
        if "exclusion_list" not in kwargs:
            kwargs["exclusion_list"] = []
        if "retry_count" not in kwargs:
            kwargs["retry_count"] = 0
        if "status" not in kwargs:
            kwargs["status"] = GradePromotionRequestStatus.PENDING_APPROVAL
        super().__init__(**kwargs)
