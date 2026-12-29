"""Opaque server-side sessions in Redis (M-24 T-281)."""

from __future__ import annotations

import json
import secrets
import time
from dataclasses import dataclass
from typing import Any, Final

from app.features.auth.passwords import hash_token
from app.infrastructure.cache.client import get_redis

_SESSION_PREFIX: Final = "auth_session:"
_SUBJECT_INDEX_PREFIX: Final = "auth_sessions_by_subject:"
_IDLE_SECONDS: Final = 24 * 60 * 60
_ABSOLUTE_SECONDS: Final = 30 * 24 * 60 * 60


@dataclass(frozen=True, slots=True)
class SessionRecord:
    subject: str
    tenant_type: str
    created_at: float
    last_seen_at: float
    absolute_expires_at: float


class SessionStoreError(Exception):
    """Redis unavailable or corrupt session payload."""


def generate_session_token() -> str:
    return secrets.token_urlsafe(32)


def _session_key(token: str) -> str:
    return f"{_SESSION_PREFIX}{hash_token(token)}"


def _subject_index_key(subject: str) -> str:
    return f"{_SUBJECT_INDEX_PREFIX}{subject}"


def _now() -> float:
    return time.time()


def _parse_record(raw: str) -> SessionRecord:
    try:
        data: dict[str, Any] = json.loads(raw)
        return SessionRecord(
            subject=str(data["subject"]),
            tenant_type=str(data["tenant_type"]),
            created_at=float(data["created_at"]),
            last_seen_at=float(data["last_seen_at"]),
            absolute_expires_at=float(data["absolute_expires_at"]),
        )
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        raise SessionStoreError("invalid session payload") from exc


async def create_session(*, subject: str, tenant_type: str) -> str:
    """Mint a new session token and persist its hash in Redis."""
    redis = get_redis()
    token = generate_session_token()
    now = _now()
    record = {
        "subject": subject,
        "tenant_type": tenant_type,
        "created_at": now,
        "last_seen_at": now,
        "absolute_expires_at": now + _ABSOLUTE_SECONDS,
    }
    key = _session_key(token)
    ttl = _ABSOLUTE_SECONDS
    try:
        await redis.set(key, json.dumps(record), ex=ttl)
        await redis.sadd(_subject_index_key(subject), hash_token(token))  # type: ignore[misc]
        await redis.expire(_subject_index_key(subject), _ABSOLUTE_SECONDS)
    except Exception as exc:
        raise SessionStoreError("redis unavailable") from exc
    return token


async def resolve_session(token: str | None) -> SessionRecord | None:
    """Load session, enforce idle + absolute expiry, slide idle window."""
    if not token:
        return None
    redis = get_redis()
    key = _session_key(token)
    try:
        raw = await redis.get(key)
    except Exception as exc:
        raise SessionStoreError("redis unavailable") from exc
    if raw is None:
        return None
    try:
        record = _parse_record(raw)
    except SessionStoreError:
        await redis.delete(key)
        return None

    now = _now()
    if now >= record.absolute_expires_at:
        await delete_session(token)
        return None
    if now - record.last_seen_at > _IDLE_SECONDS:
        await delete_session(token)
        return None

    updated = {
        "subject": record.subject,
        "tenant_type": record.tenant_type,
        "created_at": record.created_at,
        "last_seen_at": now,
        "absolute_expires_at": record.absolute_expires_at,
    }
    remaining = int(record.absolute_expires_at - now)
    remaining = max(remaining, 1)
    await redis.set(key, json.dumps(updated), ex=remaining)
    return SessionRecord(
        subject=record.subject,
        tenant_type=record.tenant_type,
        created_at=record.created_at,
        last_seen_at=now,
        absolute_expires_at=record.absolute_expires_at,
    )


async def delete_session(token: str) -> None:
    redis = get_redis()
    key = _session_key(token)
    raw = await redis.get(key)
    if raw is not None:
        try:
            record = _parse_record(raw)
            await redis.srem(  # type: ignore[misc]
                _subject_index_key(record.subject), hash_token(token)
            )
        except SessionStoreError:
            pass
    await redis.delete(key)


async def revoke_all_sessions(subject: str) -> int:
    """Delete every session for a subject. Returns count removed."""
    redis = get_redis()
    index_key = _subject_index_key(subject)
    token_hashes = await redis.smembers(index_key)  # type: ignore[misc]
    removed = 0
    for th in token_hashes:
        if await redis.delete(f"{_SESSION_PREFIX}{th}") > 0:
            removed += 1
    await redis.delete(index_key)
    return removed


def session_cookie_max_age() -> int:
    """Browser cookie lifetime — matches absolute session cap."""
    return _ABSOLUTE_SECONDS
