"""HttpOnly session cookie constants + helpers (T-244, ARCH §6.4/§6.17).

Two cookies carry the session: ``iqbalai_access`` (JWT, 24h) and
``iqbalai_access`` (opaque Redis session reference; M-24).
Both HttpOnly + Secure + SameSite=Lax + Path=/. Never JS-readable, never sent
cross-site except on a top-level GET navigation.
"""

from __future__ import annotations

from starlette.responses import Response

from app.config import get_settings
from app.features.auth.session_store import session_cookie_max_age

ACCESS_COOKIE = "iqbalai_access"
REFRESH_COOKIE = "iqbalai_refresh"

ACCESS_MAX_AGE = session_cookie_max_age()  # matches Redis absolute session cap (M-24)
REFRESH_MAX_AGE = 30 * 24 * 60 * 60  # legacy OIDC refresh — removed in M-24 Phase 5


def set_access_cookie(response: Response, *, access_token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=ACCESS_COOKIE,
        value=access_token,
        max_age=ACCESS_MAX_AGE,
        path="/",
        secure=settings.COOKIE_SECURE,
        httponly=True,
        samesite="lax",
    )


def set_refresh_cookie(response: Response, *, refresh_ref: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=REFRESH_COOKIE,
        value=refresh_ref,
        max_age=REFRESH_MAX_AGE,
        path="/",
        secure=settings.COOKIE_SECURE,
        httponly=True,
        samesite="lax",
    )


def set_session_cookies(response: Response, *, access_token: str, refresh_ref: str) -> None:
    set_access_cookie(response, access_token=access_token)
    set_refresh_cookie(response, refresh_ref=refresh_ref)


def clear_session_cookies(response: Response) -> None:
    """Clear both session cookies (also used by T-246 logout).

    Attributes must match ``set_*_cookie`` — browsers ignore a delete that
    disagrees on Path/Secure/SameSite, which would leave a "logged out" UI
    still holding a live HttpOnly session cookie (T-246).
    """
    settings = get_settings()
    for key in (ACCESS_COOKIE, REFRESH_COOKIE):
        response.delete_cookie(
            key,
            path="/",
            secure=settings.COOKIE_SECURE,
            httponly=True,
            samesite="lax",
        )
