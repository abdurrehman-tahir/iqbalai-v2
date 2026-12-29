"""Single-use email verification / password-reset tokens (M-24)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.exceptions import AuthenticationError, ValidationError
from app.features.auth.models import AuthEmailToken, AuthEmailTokenPurpose
from app.features.auth.passwords import generate_opaque_token, hash_token
from app.infrastructure.notifications.email import send_account_email


async def _purge_expired(
    session: AsyncSession, identity_id: str, purpose: AuthEmailTokenPurpose
) -> None:
    now = datetime.now(timezone.utc)
    result = await session.execute(
        select(AuthEmailToken).where(
            AuthEmailToken.identity_id == identity_id,
            AuthEmailToken.purpose == purpose,
            AuthEmailToken.used_at.is_(None),
        )
    )
    for row in result.scalars():
        if row.expires_at < now:
            row.used_at = now


async def mint_email_token(
    session: AsyncSession,
    *,
    identity_id: str,
    purpose: AuthEmailTokenPurpose,
    ttl_minutes: int,
) -> str:
    await _purge_expired(session, identity_id, purpose)
    plain = generate_opaque_token()
    token = AuthEmailToken(
        identity_id=identity_id,
        purpose=purpose,
        token_hash=hash_token(plain),
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=ttl_minutes),
    )
    session.add(token)
    await session.flush()
    return plain


async def consume_email_token(
    session: AsyncSession,
    *,
    plain: str,
    purpose: AuthEmailTokenPurpose,
) -> AuthEmailToken:
    token_hash = hash_token(plain)
    result = await session.execute(
        select(AuthEmailToken).where(
            AuthEmailToken.token_hash == token_hash,
            AuthEmailToken.purpose == purpose,
        )
    )
    row = result.scalar_one_or_none()
    if row is None:
        raise AuthenticationError("Invalid or expired token")
    now = datetime.now(timezone.utc)
    if row.used_at is not None or row.expires_at < now:
        raise AuthenticationError("Invalid or expired token")
    row.used_at = now
    await session.flush()
    return row


async def send_verification_email(*, to: str, plain_token: str) -> None:
    settings = get_settings()
    url = f"{settings.APP_URL}/verify-email?token={plain_token}"
    await send_account_email(
        to=to,
        subject="Verify your IqbalAI email",
        body=f"Open this link to verify your email (expires in 24 hours):\n{url}\n",
        template_key="account.verify_email",
    )


async def send_password_reset_email(*, to: str, plain_token: str) -> None:
    settings = get_settings()
    url = f"{settings.APP_URL}/reset-password?token={plain_token}"
    await send_account_email(
        to=to,
        subject="Reset your IqbalAI password",
        body=f"Open this link to set a new password (expires in 30 minutes):\n{url}\n",
        template_key="account.reset_password",
    )


def assert_email_provider_allows_links() -> None:
    settings = get_settings()
    if settings.APP_ENV == "production" and settings.EMAIL_PROVIDER == "log":
        raise ValidationError("EMAIL_PROVIDER=log is not allowed in production")
