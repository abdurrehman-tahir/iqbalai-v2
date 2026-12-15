"""Best-effort NATS publish for promotion lifecycle events — T-257 / ARCH §9.3."""

from __future__ import annotations

from typing import Any

import structlog

logger = structlog.get_logger(__name__)


async def publish_promotion_event(*, event_type: str, payload: dict[str, Any]) -> None:
    """Publish ``promotion.*`` subjects (requested|approved|executed|failed)."""
    try:
        from app.infrastructure.events.publisher import publish

        await publish(event_type, event_type, payload)
    except Exception as exc:
        logger.warning(
            "promotion_event_publish_skipped",
            event_type=event_type,
            error=str(exc),
        )
