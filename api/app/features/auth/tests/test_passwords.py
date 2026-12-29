"""Unit tests for password hashing (M-24 T-282)."""

from __future__ import annotations

import base64
import hashlib

import pytest

from app.features.auth import passwords as pw


@pytest.mark.asyncio
async def test_hash_and_verify_argon2() -> None:
    hashed = await pw.hash_password("Str0ng-enough!")
    assert hashed.startswith("$argon2")
    assert await pw.verify_password("Str0ng-enough!", hashed)
    assert not await pw.verify_password("wrong", hashed)


@pytest.mark.asyncio
async def test_rejects_common_password() -> None:
    with pytest.raises(ValueError, match="common"):
        await pw.hash_password("password")


@pytest.mark.asyncio
async def test_pbkdf2_sha256_legacy() -> None:
    plain = "legacy-pass-1"
    salt = "randomsalt"
    iterations = 260_000
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        plain.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    )
    stored = f"pbkdf2_sha256${iterations}${salt}${base64.b64encode(digest).decode('ascii')}"
    assert await pw.verify_password(plain, stored)
    assert pw.needs_rehash_after_verify(stored)


@pytest.mark.asyncio
async def test_unknown_user_uses_dummy_hash() -> None:
    assert not await pw.verify_password("anything", None)
