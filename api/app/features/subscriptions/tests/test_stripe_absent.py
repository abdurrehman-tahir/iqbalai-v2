"""T-266 — Stripe SDK stays uninstalled; webhook stays unmounted."""

from __future__ import annotations

import tomllib
from pathlib import Path

from app.api.v1.router import router as v1_router
from app.config import Settings

_API_ROOT = Path(__file__).resolve().parents[4]
_PYPROJECT = _API_ROOT / "pyproject.toml"
_APP_ROOT = _API_ROOT / "app"


def test_stripe_is_not_a_python_dependency() -> None:
    data = tomllib.loads(_PYPROJECT.read_text(encoding="utf-8"))
    deps = data.get("project", {}).get("dependencies", [])
    names = [str(item).split("[", 1)[0].split("=", 1)[0].strip().lower() for item in deps]
    assert "stripe" not in names


def test_no_stripe_sdk_import_in_app() -> None:
    offenders: list[str] = []
    for path in _APP_ROOT.rglob("*.py"):
        if "tests" in path.parts:
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped.startswith("import stripe") or stripped.startswith("from stripe"):
                offenders.append(str(path.relative_to(_API_ROOT)))
                break
    assert offenders == []


def test_stripe_webhook_route_is_not_mounted() -> None:
    paths = [getattr(route, "path", "") for route in v1_router.routes]
    assert not any("stripe" in path for path in paths)


def test_stripe_env_placeholders_default_empty() -> None:
    assert Settings.model_fields["STRIPE_API_KEY"].default == ""
    assert Settings.model_fields["STRIPE_WEBHOOK_SECRET"].default == ""
