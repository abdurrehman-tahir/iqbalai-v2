"""Auth endpoint rate limits (M-24)."""

from __future__ import annotations

from fastapi import Request

from app.core.exceptions import PreconditionFailedError
from app.infrastructure.cache.client import get_redis


async def check_auth_rate_limit(
    *,
    request: Request,
    email: str | None,
    scope: str,
    max_per_window: int = 10,
    window_seconds: int = 900,
) -> None:
    redis = get_redis()
    ip = request.client.host if request.client else "unknown"
    keys = [f"auth_rl:{scope}:ip:{ip}"]
    if email:
        keys.append(f"auth_rl:{scope}:email:{email.strip().lower()}")
    for key in keys:
        count = await redis.incr(key)
        if count == 1:
            await redis.expire(key, window_seconds)
        if count > max_per_window:
            raise PreconditionFailedError("Too many attempts — try again later")
