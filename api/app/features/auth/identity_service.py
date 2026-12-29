"""Auth identity lifecycle — replaces Authentik REST client (M-24)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Protocol

import structlog
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError
from app.features.auth.identity_repository import AuthIdentityRepository, normalize_email
from app.features.auth.models import AuthIdentity, AuthTenantType
from app.features.auth.passwords import hash_password
from app.features.auth.session_store import revoke_all_sessions

logger = structlog.get_logger(__name__)


class IdentityServiceProtocol(Protocol):
    async def create_user(self, *, email: str, name: str, is_active: bool = False) -> str: ...

    async def find_user_by_email(self, email: str) -> str | None: ...

    async def set_password(self, authentik_id: str, password: str) -> None: ...

    async def activate_user(self, authentik_id: str) -> None: ...

    async def deactivate_user(self, authentik_id: str) -> None: ...

    async def add_to_group(self, authentik_id: str, group_slug: str) -> None: ...

    async def set_tenant_type(self, authentik_id: str, tenant_type: str) -> None: ...

    async def set_attributes(self, authentik_id: str, attributes: dict[str, str]) -> None: ...


class IdentityService:
    """Manages ``public.auth_identities`` rows (subject == legacy authentik_id)."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repo = AuthIdentityRepository(session)

    async def create_user(self, *, email: str, name: str, is_active: bool = False) -> str:
        del name  # display name lives on school/independent user rows only
        normalized = normalize_email(email)
        existing = await self._repo.get_by_email(normalized)
        if existing is not None:
            raise ConflictError(f"Identity already exists for '{normalized}'")
        subject = str(uuid.uuid4())
        identity = AuthIdentity(
            subject=subject,
            email=normalized,
            password_hash=None,
            tenant_type=AuthTenantType.SCHOOL,
            is_active=is_active,
            email_verified_at=None,
        )
        self._session.add(identity)
        try:
            await self._session.flush()
        except IntegrityError as exc:
            raise ConflictError("Identity already exists") from exc
        logger.info("auth_identity_created", subject=subject, email=normalized, is_active=is_active)
        return subject

    async def create_independent_user(
        self,
        *,
        email: str,
        password: str,
        is_active: bool = True,
        email_verified: bool = False,
    ) -> str:
        normalized = normalize_email(email)
        subject = str(uuid.uuid4())
        pw_hash = await hash_password(password)
        verified_at = datetime.now(timezone.utc) if email_verified else None
        identity = AuthIdentity(
            subject=subject,
            email=normalized,
            password_hash=pw_hash,
            tenant_type=AuthTenantType.INDEPENDENT,
            is_active=is_active,
            email_verified_at=verified_at,
            password_changed_at=datetime.now(timezone.utc),
        )
        self._session.add(identity)
        await self._session.flush()
        return subject

    async def find_user_by_email(self, email: str) -> str | None:
        row = await self._repo.get_by_email(normalize_email(email))
        return row.subject if row else None

    async def set_password(self, authentik_id: str, password: str) -> None:
        identity = await self._require_subject(authentik_id)
        identity.password_hash = await hash_password(password)
        identity.password_changed_at = datetime.now(timezone.utc)
        await self._session.flush()
        await revoke_all_sessions(authentik_id)

    async def activate_user(self, authentik_id: str) -> None:
        identity = await self._require_subject(authentik_id)
        identity.is_active = True
        await self._session.flush()

    async def deactivate_user(self, authentik_id: str) -> None:
        identity = await self._require_subject(authentik_id)
        identity.is_active = False
        await self._session.flush()
        await revoke_all_sessions(authentik_id)

    async def add_to_group(self, authentik_id: str, group_slug: str) -> None:
        del authentik_id, group_slug  # groups are app-DB only after M-24

    async def set_tenant_type(self, authentik_id: str, tenant_type: str) -> None:
        identity = await self._require_subject(authentik_id)
        if tenant_type == "independent":
            identity.tenant_type = AuthTenantType.INDEPENDENT
        else:
            identity.tenant_type = AuthTenantType.SCHOOL
        await self._session.flush()

    async def set_attributes(self, authentik_id: str, attributes: dict[str, str]) -> None:
        del authentik_id, attributes

    async def _require_subject(self, subject: str) -> AuthIdentity:
        row = await self._repo.get_by_subject(subject)
        if row is None:
            raise ConflictError(f"Unknown auth subject '{subject}'")
        return row


def get_identity_service(session: AsyncSession) -> IdentityService:
    return IdentityService(session)
