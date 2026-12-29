"""Tests for safe_next_path (M-24)."""

from __future__ import annotations

import pytest

from app.features.auth.safe_redirect import safe_next_path


@pytest.mark.parametrize(
    ("candidate", "expected"),
    [
        (None, "/default"),
        ("/student", "/student"),
        ("//evil.com", "/default"),
        ("https://evil.com/x", "/default"),
    ],
)
def test_safe_next_path(candidate: str | None, expected: str) -> None:
    assert safe_next_path(candidate, default="/default") == expected
