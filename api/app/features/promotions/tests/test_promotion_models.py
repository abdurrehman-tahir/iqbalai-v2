"""T-250 — grade_promotion_requests model + schema round-trip."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.db.base import Base, SoftDeleteMixin
from app.features.promotions.models import GradePromotionRequest, GradePromotionRequestStatus
from app.features.promotions.repository import GradePromotionRequestRepository
from app.features.promotions.schemas import GradePromotionRequestRead

_MIGRATION = (
    Path(__file__).resolve().parents[4]
    / "alembic"
    / "versions"
    / "school"
    / "0084_grade_promotion_requests.py"
)

_ARCH_STATUSES = frozenset(
    {
        "pending_approval",
        "approved",
        "rejected",
        "executing",
        "executed",
        "expired",
        "failed",
    }
)


def test_status_enum_matches_arch_6_21() -> None:
    assert {s.value for s in GradePromotionRequestStatus} == _ARCH_STATUSES


def test_table_registered_school_only_with_soft_delete() -> None:
    assert "school.grade_promotion_requests" in Base.metadata.tables
    assert "independent.grade_promotion_requests" not in Base.metadata.tables
    assert issubclass(GradePromotionRequest, SoftDeleteMixin)


def test_columns_cover_ticket_intent() -> None:
    cols = {c.name for c in Base.metadata.tables["school.grade_promotion_requests"].columns}
    assert {
        "id",
        "school_id",
        "initiating_grade_id",
        "target_grade_id",
        "initiated_by_user_id",
        "approved_by_user_id",
        "exclusion_list",
        "status",
        "requested_at",
        "approved_at",
        "executed_at",
        "rejection_reason",
        "failure_reason",
        "retry_count",
        "created_at",
        "updated_at",
        "deleted_at",
    } <= cols


def test_fk_ondelete_and_indexes() -> None:
    table = Base.metadata.tables["school.grade_promotion_requests"]
    fks = {fk.parent.name: fk.ondelete for fk in table.foreign_keys}
    assert fks["school_id"] == "RESTRICT"
    assert fks["initiating_grade_id"] == "RESTRICT"
    assert fks["target_grade_id"] == "SET NULL"
    assert fks["initiated_by_user_id"] == "RESTRICT"
    assert fks["approved_by_user_id"] == "SET NULL"

    indexed = {idx.name for idx in table.indexes}
    assert "ix_grade_promotion_requests_school_id" in indexed
    assert "ix_grade_promotion_requests_initiating_grade_id" in indexed
    assert "ix_grade_promotion_requests_target_grade_id" in indexed
    assert "ix_grade_promotion_requests_initiated_by_user_id" in indexed


def test_exclusion_list_round_trips_via_schema() -> None:
    now = datetime.now(timezone.utc)
    row = GradePromotionRequest(
        school_id="school-1",
        initiating_grade_id="grade-9",
        initiated_by_user_id="coord-1",
        exclusion_list=["stu-held-1", "stu-held-2"],
        requested_at=now,
    )
    assert row.status == GradePromotionRequestStatus.PENDING_APPROVAL
    assert row.exclusion_list == ["stu-held-1", "stu-held-2"]

    read = GradePromotionRequestRead.model_validate(row)
    assert read.exclusion_list == ["stu-held-1", "stu-held-2"]
    assert read.status == GradePromotionRequestStatus.PENDING_APPROVAL
    assert read.target_grade_id is None
    assert read.retry_count == 0


@pytest.mark.asyncio
async def test_repository_create_flushes_pending_row() -> None:
    session = MagicMock()
    session.add = MagicMock()
    session.flush = AsyncMock()
    session.execute = AsyncMock()

    repo = GradePromotionRequestRepository(session)
    now = datetime.now(timezone.utc)
    row = GradePromotionRequest(
        school_id="school-1",
        initiating_grade_id="grade-9",
        initiated_by_user_id="coord-1",
        exclusion_list=["stu-a"],
        requested_at=now,
    )
    saved = await repo.create(row)
    session.add.assert_called_once_with(row)
    session.flush.assert_awaited_once()
    assert saved.exclusion_list == ["stu-a"]
    assert saved.status == GradePromotionRequestStatus.PENDING_APPROVAL


def test_migration_revises_0083_and_is_reversible() -> None:
    text = _MIGRATION.read_text(encoding="utf-8")
    assert 'revision: str = "school_0084"' in text
    assert 'down_revision: str = "school_0083"' in text
    assert "def downgrade()" in text
    assert "pending_approval" in text
    assert "grade_promotion_requests_status_enum" in text
