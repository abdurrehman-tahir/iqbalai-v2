"""Persistence for ``public.auth_identities`` (M-24)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.auth.models import AuthIdentity


def normalize_email(email: str) -> str:
    return email.strip().lower()


class AuthIdentityRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_email(self, email: str) -> AuthIdentity | None:
        normalized = normalize_email(email)
        result = await self._session.execute(
            select(AuthIdentity).where(AuthIdentity.email == normalized)
        )
        return result.scalar_one_or_none()

    async def get_by_subject(self, subject: str) -> AuthIdentity | None:
        result = await self._session.execute(
            select(AuthIdentity).where(AuthIdentity.subject == subject)
        )
        return result.scalar_one_or_none()
