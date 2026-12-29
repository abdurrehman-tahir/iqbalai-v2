"""Password hashing and verification — Argon2id + legacy Django PBKDF2 (M-24 T-280)."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import secrets
from typing import Final

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

_MIN_LENGTH: Final = 8
_MAX_LENGTH: Final = 128

# Small denylist; extend via AMENDMENTS if we ship a file-based list later.
_COMMON_PASSWORDS: Final[frozenset[str]] = frozenset(
    {
        "password",
        "password1",
        "12345678",
        "qwerty123",
        "iqbalai",
        "admin123",
        "letmein",
        "welcome1",
    }
)

_hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65_536,
    parallelism=4,
    hash_len=32,
    salt_len=16,
)

# Constant-time dummy verification when the user is unknown (timing parity).
_DUMMY_HASH: Final = _hasher.hash("iqbalai-timing-dummy-secret")


def validate_password_policy(plain: str) -> None:
    """Raise ValueError with a safe message if the password is rejected."""
    if len(plain) < _MIN_LENGTH:
        raise ValueError("Password must be at least 8 characters.")
    if len(plain) > _MAX_LENGTH:
        raise ValueError("Password must be at most 128 characters.")
    normalized = plain.strip().lower()
    if normalized in _COMMON_PASSWORDS:
        raise ValueError("Password is too common; choose a stronger one.")


async def hash_password(plain: str) -> str:
    validate_password_policy(plain)
    return await asyncio.to_thread(_hasher.hash, plain)


async def verify_password(plain: str, stored_hash: str | None) -> bool:
    """Verify Argon2id or upgrade legacy pbkdf2_sha256 (Django / Authentik)."""
    if not stored_hash:
        await asyncio.to_thread(_verify_dummy, plain)
        return False
    if stored_hash.startswith("$argon2"):
        return await asyncio.to_thread(_verify_argon2, plain, stored_hash)
    if stored_hash.startswith("pbkdf2_sha256$"):
        return await asyncio.to_thread(_verify_pbkdf2_sha256, plain, stored_hash)
    await asyncio.to_thread(_verify_dummy, plain)
    return False


def needs_rehash_after_verify(stored_hash: str) -> bool:
    """True when a successful login should replace the stored hash with Argon2id."""
    if stored_hash.startswith("$argon2"):
        return _hasher.check_needs_rehash(stored_hash)
    return stored_hash.startswith("pbkdf2_sha256$")


def _verify_argon2(plain: str, stored_hash: str) -> bool:
    try:
        return _hasher.verify(stored_hash, plain)
    except VerifyMismatchError:
        return False


def _verify_dummy(plain: str) -> None:
    try:
        _hasher.verify(_DUMMY_HASH, plain)
    except VerifyMismatchError:
        pass


def _verify_pbkdf2_sha256(plain: str, stored_hash: str) -> bool:
    """Django-style: pbkdf2_sha256$iterations$salt$base64hash."""
    parts = stored_hash.split("$", 3)
    if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
        return False
    try:
        iterations = int(parts[1])
    except ValueError:
        return False
    salt = parts[2]
    expected_b64 = parts[3]
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        plain.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    )
    actual_b64 = base64.b64encode(digest).decode("ascii")
    return hmac.compare_digest(actual_b64, expected_b64)


def generate_opaque_token() -> str:
    """URL-safe single-use token (plaintext only in email; store SHA-256)."""
    return secrets.token_urlsafe(32)


def hash_token(plain: str) -> str:
    return hashlib.sha256(plain.encode("utf-8")).hexdigest()
