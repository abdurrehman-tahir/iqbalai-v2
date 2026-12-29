"""Tests for the E2E auth seed (M-24).

Drives ``provision_school_users`` / ``provision_independent_users`` with a fake
``IdentityService`` — no Postgres needed.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

_SEED_PATH = Path(__file__).resolve().parents[2] / "scripts" / "seed_e2e_auth_users.py"
_SEED_DEV_PATH = Path(__file__).resolve().parents[2] / "scripts" / "seed_dev.py"


def _load(path: Path, name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _load_seed_e2e() -> ModuleType:
    _load(_SEED_DEV_PATH, "seed_dev")
    return _load(_SEED_PATH, "seed_e2e_auth_users")


class _FakeIdentityClient:
    def __init__(self) -> None:
        self.by_email: dict[str, str] = {}
        self.passwords: dict[str, str] = {}
        self.tenant_types: dict[str, str] = {}
        self.active: set[str] = set()
        self._next_pk = 1

    async def create_user(self, *, email: str, name: str, is_active: bool = False) -> str:
        del name
        pk = f"identity-subject-{self._next_pk}"
        self._next_pk += 1
        self.by_email[email] = pk
        if is_active:
            self.active.add(pk)
        return pk

    async def find_user_by_email(self, email: str) -> str | None:
        return self.by_email.get(email)

    async def activate_user(self, authentik_id: str) -> None:
        self.active.add(authentik_id)

    async def deactivate_user(self, authentik_id: str) -> None:
        self.active.discard(authentik_id)

    async def set_password(self, authentik_id: str, password: str) -> None:
        self.passwords[authentik_id] = password

    async def set_attributes(self, authentik_id: str, attributes: dict[str, str]) -> None:
        del authentik_id, attributes

    async def add_to_group(self, authentik_id: str, group_slug: str) -> None:
        del authentik_id, group_slug

    async def set_tenant_type(self, authentik_id: str, tenant_type: str) -> None:
        self.tenant_types[authentik_id] = tenant_type


@pytest.mark.asyncio
async def test_provision_school_users_creates_real_identities_for_every_seed_user() -> None:
    seed_e2e = _load_seed_e2e()
    identity = _FakeIdentityClient()

    provisioned = await seed_e2e.provision_school_users(identity)

    assert len(provisioned) == len(seed_e2e.seed_dev.SEED_USERS)
    for original, result in zip(seed_e2e.seed_dev.SEED_USERS, provisioned, strict=True):
        assert result.authentik_id != original.authentik_id
        assert result.authentik_id.startswith("identity-subject-")
        assert result.email == original.email
        assert result.role == original.role
        assert identity.passwords[result.authentik_id] == seed_e2e.E2E_SEED_PASSWORD
        assert result.authentik_id in identity.active


@pytest.mark.asyncio
async def test_provision_independent_users_creates_real_identities() -> None:
    seed_e2e = _load_seed_e2e()
    identity = _FakeIdentityClient()

    provisioned = await seed_e2e.provision_independent_users(identity)

    assert len(provisioned) == len(seed_e2e.seed_dev.SEED_INDEPENDENT_USERS)
    for result in provisioned:
        assert result.authentik_id.startswith("identity-subject-")
        assert result.authentik_id in identity.active
        assert identity.tenant_types.get(result.authentik_id) == "independent"


@pytest.mark.asyncio
async def test_reprovisioning_reuses_the_existing_identity_not_a_duplicate() -> None:
    seed_e2e = _load_seed_e2e()
    identity = _FakeIdentityClient()

    first = await seed_e2e.provision_school_users(identity)
    second = await seed_e2e.provision_school_users(identity)

    assert {u.authentik_id for u in first} == {u.authentik_id for u in second}
    assert len(identity.by_email) == len(seed_e2e.seed_dev.SEED_USERS)


@pytest.mark.asyncio
async def test_reprovisioning_still_resets_password_and_activation() -> None:
    seed_e2e = _load_seed_e2e()
    identity = _FakeIdentityClient()

    await seed_e2e.provision_school_users(identity)
    provisioned_id = next(iter(identity.by_email.values()))
    identity.active.discard(provisioned_id)

    await seed_e2e.provision_school_users(identity)

    assert provisioned_id in identity.active
