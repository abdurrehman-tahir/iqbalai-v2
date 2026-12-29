"""Auth endpoints — in-house email/password + sessions (M-24)."""

from __future__ import annotations

from typing import Any

import structlog
from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cookies import ACCESS_COOKIE, clear_session_cookies, set_access_cookie
from app.core.dependencies import get_current_user, get_db
from app.core.responses import SuccessEnvelope, success
from app.features.auth.rate_limit import check_auth_rate_limit
from app.features.auth.safe_redirect import safe_next_path
from app.features.auth.schemas import (
    ChangePasswordRequest,
    EmailTokenRequest,
    ForgotPasswordRequest,
    GenericMessageResponse,
    LoginRequest,
    LoginResponse,
    MeResponse,
    PostLoginResponse,
    ResendVerificationRequest,
    ResetPasswordRequest,
)
from app.features.auth.service import AuthService, get_post_login_path
from app.features.auth.session_store import create_session, delete_session

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/login",
    response_model=SuccessEnvelope[LoginResponse],
    operation_id="auth_login_password",
    summary="Email + password login",
)
async def login_password(
    request: Request,
    body: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
    next: str | None = None,
) -> dict[str, Any]:
    await check_auth_rate_limit(request=request, email=str(body.email), scope="login")
    svc = AuthService(db)
    raw = await svc.login_with_password(body.email, body.password)
    subject = str(raw.pop("_session_subject"))
    tenant_type = str(raw.pop("_session_tenant_type"))
    await db.commit()

    role = str(raw["role"])
    tos_required = bool(raw["tos_acceptance_required"])
    redirect_path = (
        "/auth/callback?tos_required=1"
        if tos_required
        else safe_next_path(next, default=get_post_login_path(role))
    )

    session_token = await create_session(subject=subject, tenant_type=tenant_type)
    set_access_cookie(response, access_token=session_token)

    payload = {**raw, "redirect_path": redirect_path}
    logger.info("password_login_succeeded", user_id=raw.get("user_id"), role=role)
    return success(LoginResponse.model_validate(payload).model_dump())


@router.post(
    "/post-login",
    response_model=SuccessEnvelope[PostLoginResponse],
    operation_id="post_login",
    summary="Post-login ToS / provisioning (legacy session callers)",
)
async def post_login(
    claims: dict[str, object] = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    result = await AuthService(db).post_login(claims)
    return success(PostLoginResponse.model_validate(result).model_dump())


@router.get(
    "/me",
    response_model=SuccessEnvelope[MeResponse],
    operation_id="auth_me",
    summary="Current user display state",
)
async def me(claims: dict[str, object] = Depends(get_current_user)) -> dict[str, Any]:
    district_id = claims.get("district_id")
    school_id = claims.get("school_id")
    return success(
        MeResponse(
            user_id=str(claims.get("user_id", "")),
            email=str(claims.get("email", "")),
            role=str(claims.get("role", "")),
            tenant_type=str(claims.get("tenant_type", "school")),
            district_id=district_id if isinstance(district_id, str) else None,
            school_id=school_id if isinstance(school_id, str) else None,
        ).model_dump()
    )


@router.post(
    "/logout",
    response_model=None,
    operation_id="auth_logout",
    summary="Logout — destroy server session",
    status_code=204,
)
async def logout(request: Request, response: Response) -> None:
    token = request.cookies.get(ACCESS_COOKIE)
    if token:
        await delete_session(token)
    clear_session_cookies(response)
    logger.info("logout_succeeded")
    return None


@router.post(
    "/forgot-password",
    response_model=SuccessEnvelope[GenericMessageResponse],
    operation_id="auth_forgot_password",
    summary="Request password reset email",
)
async def forgot_password(
    request: Request,
    body: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await check_auth_rate_limit(request=request, email=str(body.email), scope="forgot")
    await AuthService(db).forgot_password(str(body.email))
    await db.commit()
    return success(GenericMessageResponse().model_dump())


@router.post(
    "/reset-password",
    response_model=SuccessEnvelope[GenericMessageResponse],
    operation_id="auth_reset_password",
    summary="Reset password with single-use token",
)
async def reset_password(
    body: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await AuthService(db).reset_password(body.token, body.password)
    await db.commit()
    return success(GenericMessageResponse().model_dump())


@router.post(
    "/change-password",
    response_model=SuccessEnvelope[GenericMessageResponse],
    operation_id="auth_change_password",
    summary="Change password (authenticated)",
)
async def change_password(
    body: ChangePasswordRequest,
    claims: dict[str, object] = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await AuthService(db).change_password(
        subject=str(claims.get("sub", "")),
        current_password=body.current_password,
        new_password=body.new_password,
    )
    await db.commit()
    return success(GenericMessageResponse().model_dump())


@router.post(
    "/verify-email",
    response_model=SuccessEnvelope[GenericMessageResponse],
    operation_id="auth_verify_email",
    summary="Verify email with token",
)
async def verify_email(
    body: EmailTokenRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await AuthService(db).verify_email(body.token)
    await db.commit()
    return success(GenericMessageResponse().model_dump())


@router.post(
    "/resend-verification",
    response_model=SuccessEnvelope[GenericMessageResponse],
    operation_id="auth_resend_verification",
    summary="Resend email verification",
)
async def resend_verification(
    request: Request,
    body: ResendVerificationRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await check_auth_rate_limit(request=request, email=str(body.email), scope="resend")
    await AuthService(db).resend_verification(str(body.email))
    await db.commit()
    return success(GenericMessageResponse().model_dump())
