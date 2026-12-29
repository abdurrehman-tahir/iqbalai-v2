"""In-memory identity stub for unit tests (M-24)."""

from __future__ import annotations

import uuid

import structlog

logger = structlog.get_logger(__name__)


class DevIdentityClient:
    """Mirrors the IdentityServiceProtocol surface without a database."""

    def __init__(self) -> None:
        self._users: dict[str, dict[str, object]] = {}

    async def create_user(self, *, email: str, name: str, is_active: bool = False) -> str:
        del name
        pk = str(uuid.uuid4())
        self._users[pk] = {"email": email, "is_active": is_active, "password": None}
        logger.info("dev_identity_created", subject=pk, email=email)
        return pk

    async def create_independent_user(
        self,
        *,
        email: str,
        password: str,
        is_active: bool = True,
        email_verified: bool = False,
    ) -> str:
        del email_verified
        pk = await self.create_user(email=email, name=email, is_active=is_active)
        await self.set_tenant_type(pk, "independent")
        await self.set_password(pk, password)
        return pk

    async def find_user_by_email(self, email: str) -> str | None:
        for pk, user in self._users.items():
            if user["email"] == email:
                return pk
        return None

    async def activate_user(self, authentik_id: str) -> None:
        if authentik_id in self._users:
            self._users[authentik_id]["is_active"] = True

    async def deactivate_user(self, authentik_id: str) -> None:
        if authentik_id in self._users:
            self._users[authentik_id]["is_active"] = False

    async def set_password(self, authentik_id: str, password: str) -> None:
        if authentik_id in self._users:
            self._users[authentik_id]["password"] = password

    async def set_attributes(self, authentik_id: str, attributes: dict[str, str]) -> None:
        del authentik_id, attributes

    async def add_to_group(self, authentik_id: str, group_slug: str) -> None:
        del authentik_id, group_slug

    async def set_tenant_type(self, authentik_id: str, tenant_type: str) -> None:
        del authentik_id, tenant_type
