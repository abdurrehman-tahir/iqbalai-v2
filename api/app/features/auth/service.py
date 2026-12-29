"""Auth service — post-login logic (T-016)."""

from __future__ import annotations

from datetime import datetime, timezone

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AccountDeactivatedError, AccountSuspendedError, AuthenticationError
from app.core.tenant import get_tenant_type
from app.features.auth.email_tokens import (
    assert_email_provider_allows_links,
    consume_email_token,
    mint_email_token,
    send_password_reset_email,
    send_verification_email,
)
from app.features.auth.identity_repository import AuthIdentityRepository, normalize_email
from app.features.auth.models import AuthEmailTokenPurpose, AuthIdentity
from app.features.auth.passwords import hash_password, needs_rehash_after_verify, verify_password
from app.features.independent_users.models import IndependentUserAccountStatus
from app.features.independent_users.service import IndependentUserService
from app.features.parent_signup.service import (
    PARENT_STATE_ACTIVE_UNLINKED,
    ParentSignupService,
)
from app.features.tos.repository import TosRepository
from app.features.users.models import UserAccountStatus, UserRole
from app.features.users.service import UserService

logger = structlog.get_logger(__name__)

# T-244: role -> dashboard path for the server-side OIDC redirect (ARCH §6.4
# step 11). MUST stay in sync with frontend/src/lib/auth.ts's ALL_ROLES /
# getPostLoginPath (T-239) — same 9-role set, same paths. That FE mapping is
# still used separately for the client-side ToS-accept redirect.
_ROLE_DASHBOARD_PATH: dict[str, str] = {
    "platform_admin": "/admin",
    "district_admin": "/admin/district/schools",
    "school_admin": "/school/admin",
    "coordinator": "/coordinator",
    "teacher": "/teacher",
    "student": "/student",
    "parent": "/parent",
    "independent_teacher": "/independent/teacher",
    "independent_student": "/independent/student",
}


def get_post_login_path(role: str) -> str:
    """Dashboard path for `role`, or raise if the role is unrecognized.

    Raising (rather than a silent fallback) matches T-239's `never`-guard
    intent on the frontend side — an unmapped role should fail loudly, not
    quietly misroute someone to /admin.
    """
    path = _ROLE_DASHBOARD_PATH.get(role)
    if path is None:
        raise ValueError(f"get_post_login_path: unhandled role {role!r}")
    return path


class AuthService:
    """Handles post-OIDC-callback business logic."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._user_svc = UserService(session)
        self._independent_user_svc = IndependentUserService(session)
        self._parent_signup_svc = ParentSignupService(session)
        self._tos_repo = TosRepository(session)

    async def login_with_password(self, email: str, password: str) -> dict[str, object]:
        """Verify credentials against ``auth_identities`` and run post-login hooks."""
        repo = AuthIdentityRepository(self._session)
        identity = await repo.get_by_email(normalize_email(email))
        stored_hash = identity.password_hash if identity is not None else None
        ok = await verify_password(password, stored_hash)
        if identity is None or not ok:
            logger.info("login_failed", reason="invalid_credentials")
            raise AuthenticationError("Invalid email or password")

        if not identity.is_active:
            raise AuthenticationError("Invalid email or password")

        if stored_hash is not None and needs_rehash_after_verify(stored_hash):
            identity.password_hash = await hash_password(password)
            await self._session.flush()

        claims: dict[str, object] = {
            "sub": identity.subject,
            "email": identity.email,
            "tenant_type": identity.tenant_type.value,
        }
        result = await self.post_login(claims)
        result["email"] = identity.email
        result["_session_subject"] = identity.subject
        result["_session_tenant_type"] = identity.tenant_type.value
        return result

    async def forgot_password(self, email: str) -> None:
        assert_email_provider_allows_links()
        row = await AuthIdentityRepository(self._session).get_by_email(normalize_email(email))
        if row is None:
            return
        plain = await mint_email_token(
            self._session,
            identity_id=row.id,
            purpose=AuthEmailTokenPurpose.RESET_PASSWORD,
            ttl_minutes=30,
        )
        await send_password_reset_email(to=row.email, plain_token=plain)

    async def reset_password(self, token: str, new_password: str) -> None:
        consumed = await consume_email_token(
            self._session,
            plain=token,
            purpose=AuthEmailTokenPurpose.RESET_PASSWORD,
        )
        result = await self._session.execute(
            select(AuthIdentity).where(AuthIdentity.id == consumed.identity_id)
        )
        ident = result.scalar_one()
        ident.password_hash = await hash_password(new_password)
        ident.password_changed_at = datetime.now(timezone.utc)
        from app.features.auth.session_store import revoke_all_sessions

        await revoke_all_sessions(ident.subject)

    async def change_password(
        self, subject: str, *, current_password: str, new_password: str
    ) -> None:
        repo = AuthIdentityRepository(self._session)
        identity = await repo.get_by_subject(subject)
        if identity is None or not await verify_password(current_password, identity.password_hash):
            raise AuthenticationError("Current password is incorrect")
        identity.password_hash = await hash_password(new_password)
        identity.password_changed_at = datetime.now(timezone.utc)
        from app.features.auth.session_store import revoke_all_sessions

        await revoke_all_sessions(subject)

    async def verify_email(self, token: str) -> None:
        consumed = await consume_email_token(
            self._session,
            plain=token,
            purpose=AuthEmailTokenPurpose.VERIFY_EMAIL,
        )
        result = await self._session.execute(
            select(AuthIdentity).where(AuthIdentity.id == consumed.identity_id)
        )
        ident = result.scalar_one()
        ident.email_verified_at = datetime.now(timezone.utc)

    async def resend_verification(self, email: str) -> None:
        assert_email_provider_allows_links()
        row = await AuthIdentityRepository(self._session).get_by_email(normalize_email(email))
        if row is None or row.email_verified_at is not None:
            return
        plain = await mint_email_token(
            self._session,
            identity_id=row.id,
            purpose=AuthEmailTokenPurpose.VERIFY_EMAIL,
            ttl_minutes=24 * 60,
        )
        await send_verification_email(to=row.email, plain_token=plain)

    async def post_login(self, claims: dict[str, object]) -> dict[str, object]:
        """Called on every OIDC callback. Upserts the User row and checks ToS status.

        Returns a dict describing the login result so the frontend can decide
        whether to show the ToS modal.
        """
        tenant_type = get_tenant_type(claims)
        if tenant_type == "independent":
            return await self._post_login_independent(claims)
        return await self._post_login_school(claims)

    async def _post_login_independent(self, claims: dict[str, object]) -> dict[str, object]:
        authentik_id = str(claims.get("sub", ""))
        existing_any = await self._independent_user_svc.get_by_authentik_id_any(authentik_id)
        if existing_any is not None:
            if existing_any.deleted_at is not None:
                raise AccountDeactivatedError()
            if existing_any.status == IndependentUserAccountStatus.SUSPENDED:
                raise AccountSuspendedError()

        user, is_first_login = await self._independent_user_svc.get_or_create_from_jwt(claims)

        if user.status == IndependentUserAccountStatus.SUSPENDED:
            current_tos = await self._tos_repo.get_current_tos()
            return {
                "user_id": user.id,
                "email": user.email,
                "role": user.role.value,
                "tenant_type": "independent",
                "is_first_login": is_first_login,
                "tos_acceptance_required": current_tos is not None,
                "current_tos_version_id": current_tos.id if current_tos else None,
                "account_status": user.status.value,
            }

        current_tos = await self._tos_repo.get_current_tos()
        tos_accepted = True
        if current_tos is not None:
            tos_accepted = await self._tos_repo.has_accepted_tos(user.id, current_tos.id)

        logger.info(
            "post_login_independent",
            user_id=user.id,
            role=user.role.value,
            is_first_login=is_first_login,
            tos_accepted=tos_accepted,
        )

        return {
            "user_id": user.id,
            "email": user.email,
            "role": user.role.value,
            "tenant_type": "independent",
            "is_first_login": is_first_login,
            "tos_acceptance_required": not tos_accepted,
            "current_tos_version_id": current_tos.id if current_tos else None,
            "account_status": user.status.value,
        }

    async def _post_login_school(self, claims: dict[str, object]) -> dict[str, object]:
        authentik_id = str(claims.get("sub", ""))
        existing_any = await self._user_svc.get_by_authentik_id_any(authentik_id)
        if existing_any is not None:
            is_deactivated = (
                existing_any.deleted_at is not None
                or existing_any.status == UserAccountStatus.DEACTIVATED
            )
            if is_deactivated:
                raise AccountDeactivatedError()
            if existing_any.status == UserAccountStatus.SUSPENDED:
                if existing_any.role == UserRole.PARENT:
                    resumed = await self._parent_signup_svc.try_resume_unlinked_parent(existing_any)
                    if resumed is None:
                        raise AccountSuspendedError()
                else:
                    raise AccountSuspendedError()

        user, is_first_login = await self._user_svc.get_or_create_from_jwt(claims)

        # Suspended users must re-accept ToS before proceeding (Flow 1 §5.6).
        if user.status == UserAccountStatus.SUSPENDED:
            current_tos = await self._tos_repo.get_current_tos()
            logger.info(
                "post_login_suspended",
                user_id=user.id,
                role=user.role.value,
            )
            return {
                "user_id": user.id,
                "email": user.email,
                "role": user.role.value,
                "tenant_type": "school",
                "is_first_login": is_first_login,
                "tos_acceptance_required": current_tos is not None,
                "current_tos_version_id": current_tos.id if current_tos else None,
                "account_status": user.status.value,
            }

        # Check ToS acceptance status
        current_tos = await self._tos_repo.get_current_tos()
        tos_accepted = True
        if current_tos is not None:
            tos_accepted = await self._tos_repo.has_accepted_tos(user.id, current_tos.id)

        parent_state: str | None = None
        if user.role == UserRole.PARENT:
            profile = await self._parent_signup_svc.activate_on_login(user)
            if profile is not None and profile.is_email_verified:
                parent_state = PARENT_STATE_ACTIVE_UNLINKED

        logger.info(
            "post_login",
            user_id=user.id,
            role=user.role.value,
            is_first_login=is_first_login,
            tos_accepted=tos_accepted,
            parent_state=parent_state,
        )

        response: dict[str, object] = {
            "user_id": user.id,
            "email": user.email,
            "role": user.role.value,
            "tenant_type": "school",
            "district_id": user.district_id,
            "school_id": user.school_id,
            "is_first_login": is_first_login,
            "tos_acceptance_required": not tos_accepted,
            "current_tos_version_id": current_tos.id if current_tos else None,
            "account_status": user.status.value,
        }
        if parent_state is not None:
            response["parent_state"] = parent_state
        return response
