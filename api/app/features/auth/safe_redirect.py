"""Safe relative redirect paths after login (M-24)."""

from __future__ import annotations

import re

_SAFE_NEXT_PATH = re.compile(r"^/(?!/)[A-Za-z0-9\-._~!$&'()*+,;=:@/%]*$")


def safe_next_path(candidate: str | None, default: str) -> str:
    if candidate and _SAFE_NEXT_PATH.match(candidate):
        return candidate
    return default
