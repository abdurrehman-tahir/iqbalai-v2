"""Unit tests for Redis session store (M-24 T-282)."""

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest

from app.features.auth import session_store as sessions
from app.infrastructure.cache.client import close_redis, get_redis


@pytest.fixture(autouse=True)
async def _flush_redis() -> AsyncGenerator[None, None]:
    await close_redis()
    redis = get_redis()
    await redis.flushdb()
    yield
    await close_redis()


@pytest.mark.asyncio
async def test_create_resolve_and_slide() -> None:
    token = await sessions.create_session(subject="sub-1", tenant_type="school")
    record = await sessions.resolve_session(token)
    assert record is not None
    assert record.subject == "sub-1"
    assert record.tenant_type == "school"


@pytest.mark.asyncio
async def test_revoke_all_sessions() -> None:
    t1 = await sessions.create_session(subject="sub-2", tenant_type="independent")
    t2 = await sessions.create_session(subject="sub-2", tenant_type="independent")
    assert await sessions.resolve_session(t1) is not None
    removed = await sessions.revoke_all_sessions("sub-2")
    assert removed >= 2
    assert await sessions.resolve_session(t1) is None
    assert await sessions.resolve_session(t2) is None
