#!/usr/bin/env python3
"""Backfill ``public.auth_identities`` from existing app users (M-24 T-292).

Maps each ``school.users`` / ``independent.users`` row (by email) to an
``auth_identities`` row whose ``subject`` equals the legacy ``authentik_id``.
Does not import Authentik password hashes — operators run a separate export
step or issue password resets after cutover.

Usage (repo root):
  uv run python scripts/migrate_authentik_users.py --dry-run
  uv run python scripts/migrate_authentik_users.py
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

_API_DIR = Path(__file__).resolve().parents[1] / "api"
if str(_API_DIR) not in sys.path:
    sys.path.insert(0, str(_API_DIR))

import structlog  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app.db.session import async_session_factory  # noqa: E402
from app.features.auth.identity_repository import AuthIdentityRepository, normalize_email  # noqa: E402
from app.features.auth.models import AuthIdentity, AuthTenantType  # noqa: E402
from app.features.independent_users.models import IndependentUser  # noqa: E402
from app.features.users.models import User  # noqa: E402

logger = structlog.get_logger(__name__)


async def _migrate(*, dry_run: bool) -> int:
    created = 0
    skipped = 0
    email_conflicts: list[tuple[str, str, str]] = []
    by_email: dict[str, list[tuple[str, str, str]]] = defaultdict(list)

    async with async_session_factory() as session:
        repo = AuthIdentityRepository(session)

        school_rows = (
            await session.execute(select(User).where(User.deleted_at.is_(None)))
        ).scalars()
        for user in school_rows:
            email = normalize_email(user.email)
            by_email[email].append(("school", user.id, user.authentik_id))

        indep_rows = (await session.execute(select(IndependentUser))).scalars()
        for user in indep_rows:
            email = normalize_email(user.email)
            by_email[email].append(("independent", user.id, user.authentik_id))

        for email, occurrences in by_email.items():
            if len(occurrences) > 1:
                tenants = ", ".join(f"{t}:{uid}" for t, uid, _ in occurrences)
                email_conflicts.append((email, tenants, "duplicate_email_across_rows"))
                continue

            tenant_type, _user_id, subject = occurrences[0]
            if await repo.get_by_subject(subject):
                skipped += 1
                continue
            existing_email = await repo.get_by_email(email)
            if existing_email is not None and existing_email.subject != subject:
                email_conflicts.append(
                    (email, existing_email.subject, f"email_taken_by_{existing_email.subject}")
                )
                continue

            if dry_run:
                created += 1
                logger.info(
                    "migrate_would_create_identity",
                    email=email,
                    subject=subject,
                    tenant_type=tenant_type,
                )
                continue

            identity = AuthIdentity(
                subject=subject,
                email=email,
                password_hash=None,
                tenant_type=(
                    AuthTenantType.INDEPENDENT
                    if tenant_type == "independent"
                    else AuthTenantType.SCHOOL
                ),
                is_active=True,
                email_verified_at=datetime.now(timezone.utc),
            )
            session.add(identity)
            created += 1

        if not dry_run and created:
            await session.commit()

    logger.info(
        "migrate_authentik_users_complete",
        dry_run=dry_run,
        created=created,
        skipped_existing=skipped,
        conflicts=len(email_conflicts),
    )
    for email, detail, reason in email_conflicts:
        logger.warning("migrate_conflict", email=email, detail=detail, reason=reason)

    return 1 if email_conflicts else 0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    raise SystemExit(asyncio.run(_migrate(dry_run=args.dry_run)))


if __name__ == "__main__":
    main()