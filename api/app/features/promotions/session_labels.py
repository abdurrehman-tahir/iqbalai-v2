"""Academic-session / grade-name helpers for promotion execute (T-253)."""

from __future__ import annotations

import re


def next_academic_session(label: str) -> str:
    """Advance a ``YYYY-YYYY`` session label by one year (``2025-2026`` → ``2026-2027``)."""
    parts = label.strip().split("-")
    if len(parts) != 2 or not (parts[0].isdigit() and parts[1].isdigit()):
        raise ValueError(f"Cannot derive next academic session from '{label}'")
    start = int(parts[0])
    return f"{start + 1}-{start + 2}"


def next_grade_name(name: str, next_ordinal: int) -> str:
    """Replace the first numeric token in a grade name with ``next_ordinal``."""
    if not re.search(r"\d+", name):
        raise ValueError(f"Cannot derive next grade name from '{name}'")
    return re.sub(r"\d+", str(next_ordinal), name, count=1)
