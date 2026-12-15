"""Promotion Celery tasks — atomic execute (T-253 / ARCH §6.21 + §10.3).

Natural idempotency: re-running after ``executed`` is a no-op; enrollments for the
target session are skipped when already present. Disposable ``run_db()`` engine only.
"""

from __future__ import annotations

from typing import Any

import structlog
from celery import shared_task
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.celery_async import run_db
from app.tasks.base import tenant_task

logger = structlog.get_logger(__name__)

SOFT_TIME_LIMIT_SECONDS = 600
HARD_TIME_LIMIT_SECONDS = 630
MAX_RETRIES = 5


@tenant_task(
    queue="default",
    name="promotions.execute_promotion",
    bind=True,
    max_retries=MAX_RETRIES,
    default_retry_delay=30,
    soft_time_limit=SOFT_TIME_LIMIT_SECONDS,
    time_limit=HARD_TIME_LIMIT_SECONDS,
    acks_late=True,
    reject_on_worker_lost=True,
)
def execute_promotion(
    self: Any,
    school_id: str,
    promotion_request_id: str,
) -> dict[str, object]:
    """Atomically execute an approved non-final-grade promotion request."""
    from celery.exceptions import SoftTimeLimitExceeded  # type: ignore[import-untyped]

    logger.info(
        "promotion_execute_started",
        school_id=school_id,
        promotion_request_id=promotion_request_id,
    )
    try:
        result = run_db(
            lambda session: _execute(
                session,
                school_id=school_id,
                promotion_request_id=promotion_request_id,
            )
        )
        logger.info(
            "promotion_execute_complete",
            school_id=school_id,
            promotion_request_id=promotion_request_id,
            **result,
        )
        return result
    except SoftTimeLimitExceeded as exc:
        logger.error(
            "promotion_execute_timeout",
            school_id=school_id,
            promotion_request_id=promotion_request_id,
        )
        _retry_or_fail(self, school_id, promotion_request_id, exc)
        raise
    except Exception as exc:
        logger.exception(
            "promotion_execute_failed",
            school_id=school_id,
            promotion_request_id=promotion_request_id,
            error=str(exc),
        )
        _retry_or_fail(self, school_id, promotion_request_id, exc)
        raise


def _retry_or_fail(
    task: Any,
    school_id: str,
    promotion_request_id: str,
    exc: BaseException,
) -> None:
    retries = int(getattr(getattr(task, "request", None), "retries", 0) or 0)
    max_retries = int(getattr(task, "max_retries", MAX_RETRIES) or MAX_RETRIES)
    if retries >= max_retries:
        run_db(
            lambda session: _mark_failed(
                session,
                school_id=school_id,
                promotion_request_id=promotion_request_id,
                reason=str(exc),
            )
        )
        return
    raise task.retry(exc=exc)


async def _execute(
    session: AsyncSession,
    *,
    school_id: str,
    promotion_request_id: str,
) -> dict[str, object]:
    from app.features.promotions.service import PromotionService

    svc = PromotionService(session)
    return await svc.execute_approved(
        school_id=school_id, promotion_request_id=promotion_request_id
    )


async def _mark_failed(
    session: AsyncSession,
    *,
    school_id: str,
    promotion_request_id: str,
    reason: str,
) -> None:
    from app.features.promotions.service import PromotionService

    svc = PromotionService(session)
    await svc.mark_terminal_failure(
        school_id=school_id,
        promotion_request_id=promotion_request_id,
        reason=reason,
    )


@shared_task(  # type: ignore[misc]
    name="promotion.expire_unattended",
    queue="default",
)
def expire_unattended() -> dict[str, int]:
    """Daily beat: remind at 30 days; expire pending promotions at 60 days (T-255)."""
    return run_db(_sweep_unattended)


async def _sweep_unattended(session: AsyncSession) -> dict[str, int]:
    from app.features.promotions.service import PromotionService

    svc = PromotionService(session)
    return await svc.sweep_unattended_promotions()
