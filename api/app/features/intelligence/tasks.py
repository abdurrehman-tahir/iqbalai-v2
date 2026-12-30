"""Celery batch ingest for the question bank — T-272."""

from __future__ import annotations

from typing import Any, Literal

import structlog

from app.db.celery_async import run_db
from app.features.intelligence.bank import EmbeddingIngestError, ingest_collected_question
from app.features.intelligence.bloom import BLOOM_BATCH_COST_CAP, tag_untagged_batch
from app.tasks.base import tenant_task

logger = structlog.get_logger(__name__)


@tenant_task(
    name="intelligence.ingest_collected",
    autoretry_for=(EmbeddingIngestError,),
    retry_backoff=True,
    max_retries=3,
    soft_time_limit=120,
    time_limit=180,
    acks_late=True,
    reject_on_worker_lost=True,
)
def ingest_collected_task(
    school_id: str,
    collected_id: str,
    question_text: str,
    tenant_type: str,
    topic_id: str = "",
) -> dict[str, Any]:
    """Batch-ingest one collected question; retries on embedding failure."""

    async def _run(session: Any) -> dict[str, Any]:
        tenant: Literal["school", "independent"] = (
            "independent" if tenant_type == "independent" else "school"
        )
        row, created = await ingest_collected_question(
            session,
            tenant_type=tenant,
            tenant_scope=school_id,
            collected_id=collected_id,
            question_text=question_text,
            topic_id=topic_id or None,
        )
        await session.commit()
        return {"id": row.id, "created": created}

    result = run_db(_run)
    logger.info("question_bank_ingest_task", collected_id=collected_id, created=result["created"])
    return result


@tenant_task(
    name="intelligence.tag_bloom_batch",
    autoretry_for=(Exception,),
    retry_backoff=True,
    max_retries=3,
    soft_time_limit=180,
    time_limit=240,
    acks_late=True,
    reject_on_worker_lost=True,
)
def tag_bloom_batch_task(
    school_id: str,
    tenant_type: str,
    cost_cap: int = BLOOM_BATCH_COST_CAP,
) -> dict[str, int | bool]:
    """Batch Bloom-tag untagged bank items; over-cap remainder retries later."""

    async def _run(session: object) -> dict[str, int | bool]:
        tenant: Literal["school", "independent"] = (
            "independent" if tenant_type == "independent" else "school"
        )
        result = await tag_untagged_batch(
            session,  # type: ignore[arg-type]
            tenant_type=tenant,
            tenant_scope=school_id,
            cost_cap=cost_cap,
        )
        await session.commit()  # type: ignore[attr-defined]
        return result

    return run_db(_run)
