"""Resolve ``iqbalai_access`` cookie to JWT-shaped claims (M-24)."""

from __future__ import annotations

from app.features.auth.session_store import SessionStoreError, resolve_session


class AuthServiceUnavailable(SessionStoreError):
    """Redis down — fail closed per M-24."""


async def resolve_access_credentials(token: str) -> dict[str, object] | None:
    """Resolve opaque Redis session to minimal JWT-shaped claims."""
    try:
        record = await resolve_session(token)
    except SessionStoreError as exc:
        raise AuthServiceUnavailable("redis unavailable") from exc

    if record is None:
        return None
    return {
        "sub": record.subject,
        "tenant_type": record.tenant_type,
    }
