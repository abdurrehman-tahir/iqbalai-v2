#!/usr/bin/env python3
"""E2E auth-suite seed (M-24) — Postgres users + ``public.auth_identities``.

Provisions loginable passwords for the T-247 ``@auth @real`` Playwright suite
via ``IdentityService`` (no Authentik).

Run (from repo root, after ``docker compose up``):
    uv run python scripts/seed_e2e_auth_users.py
"""

from __future__ import annotations

import asyncio
import dataclasses
import os
import sys
from pathlib import Path

# Mirrors seed_dev.py's own path shim — the app package lives under `api/`.
_API_DIR = Path(__file__).resolve().parents[1] / "api"
if str(_API_DIR) not in sys.path:
    sys.path.insert(0, str(_API_DIR))
# scripts/ itself, for `import seed_dev` (both scripts are invoked as
# `uv run python scripts/<name>.py`, which puts this directory on sys.path[0]
# — this insert covers the case another script imports this one instead).
_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import seed_dev  # noqa: E402
import structlog  # noqa: E402

from app.features.academic_sessions.models import AcademicSession  # noqa: E402
from app.features.independent_users.models import IndependentUser  # noqa: E402
from app.features.schools.models import District, School  # noqa: E402
from app.features.users.models import User  # noqa: E402
from app.features.auth.identity_service import IdentityService  # noqa: E402

logger = structlog.get_logger(__name__)

# Dev/CI-only shared password for the seeded E2E identities — this script only
# ever targets ephemeral dev/CI Authentik instances (never production), so a
# labeled fallback default is acceptable (same convention as
# POSTGRES_PASSWORD=change_me_in_production in .env.example).
E2E_SEED_PASSWORD = os.environ.get("E2E_SEED_PASSWORD", "IqbalAI-E2E-Seed-Dev-Only-2026!")


async def _provision_auth_identity(
    identity: IdentityService,
    *,
    email: str,
    display_name: str,
    tenant_type: str,
) -> str:
    """Create-or-reuse an active password identity; returns subject (authentik_id)."""
    del display_name
    existing_id = await identity.find_user_by_email(email)
    if existing_id is not None:
        subject = existing_id
        logger.info("e2e_auth_identity_reused", email=email, subject=subject)
    else:
        subject = await identity.create_user(email=email, name=email, is_active=False)
        logger.info("e2e_auth_identity_created", email=email, subject=subject)

    if tenant_type == "independent":
        await identity.set_tenant_type(subject, "independent")
    await identity.activate_user(subject)
    await identity.set_password(subject, E2E_SEED_PASSWORD)
    return subject


async def provision_school_users(
    identity: IdentityService,
) -> tuple[seed_dev.SeedUser, ...]:
    """Return SEED_USERS rebuilt with real identity subjects as authentik_id."""
    provisioned = []
    for spec in seed_dev.SEED_USERS:
        real_id = await _provision_auth_identity(
            identity,
            email=spec.email,
            display_name=spec.display_name,
            tenant_type="school",
        )
        provisioned.append(dataclasses.replace(spec, authentik_id=real_id))
    return tuple(provisioned)


async def provision_independent_users(
    identity: IdentityService,
) -> tuple[seed_dev.SeedIndependentUser, ...]:
    """Return SEED_INDEPENDENT_USERS rebuilt with real identity subjects."""
    provisioned = []
    for spec in seed_dev.SEED_INDEPENDENT_USERS:
        real_id = await _provision_auth_identity(
            identity,
            email=spec.email,
            display_name=spec.display_name,
            tenant_type="independent",
        )
        provisioned.append(dataclasses.replace(spec, authentik_id=real_id))
    return tuple(provisioned)


async def run() -> None:
    from sqlalchemy import select

    from app.db.session import async_session_factory

    async with async_session_factory() as session:
        identity = IdentityService(session)
        school_users = await provision_school_users(identity)
        independent_users = await provision_independent_users(identity)
        await session.commit()

    async with async_session_factory() as session:

        async def get_district(district_id: str) -> District | None:
            res = await session.execute(select(District).where(District.id == district_id))
            return res.scalar_one_or_none()

        async def get_school(school_id: str) -> School | None:
            res = await session.execute(select(School).where(School.id == school_id))
            return res.scalar_one_or_none()

        async def get_session_row(session_id: str) -> AcademicSession | None:
            res = await session.execute(
                select(AcademicSession).where(AcademicSession.id == session_id)
            )
            return res.scalar_one_or_none()

        async def persist_org(row: seed_dev.OrgRow) -> None:
            session.add(row)
            await session.flush()

        org_result = await seed_dev.seed_org(get_district, get_school, get_session_row, persist_org)

        async def get_existing_user(email: str) -> User | None:
            res = await session.execute(select(User).where(User.email == email))
            return res.scalar_one_or_none()

        async def persist_user(user: User) -> None:
            session.add(user)

        user_result = await seed_dev.seed_users(school_users, get_existing_user, persist_user)

        async def get_existing_independent(email: str) -> IndependentUser | None:
            res = await session.execute(
                select(IndependentUser).where(IndependentUser.email == email)
            )
            return res.scalar_one_or_none()

        async def persist_independent(user: IndependentUser) -> None:
            session.add(user)

        independent_result = await seed_dev.seed_independent_users(
            independent_users, get_existing_independent, persist_independent
        )
        await session.commit()

    logger.info(
        "seed_e2e_auth_users.complete",
        org_created=org_result.created,
        org_updated=org_result.updated,
        school_users_created=user_result.created,
        school_users_updated=user_result.updated,
        independent_users_created=independent_result.created,
        independent_users_updated=independent_result.updated,
        total_roles=len(school_users) + len(independent_users),
    )


def main() -> None:
    asyncio.run(run())


if __name__ == "__main__":
    main()
