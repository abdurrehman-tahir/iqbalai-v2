"""Pydantic schemas for Subscription Tier endpoints — T-022."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class SubscriptionTierRead(BaseModel):
    """Response schema for a single SubscriptionTier."""

    id: str
    name: str
    slug: str
    description: str | None
    applies_to: str
    pricing_monthly_pkr: int
    caps: dict[str, Any] | None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class SubscriptionTierCreate(BaseModel):
    """Payload for creating a new SubscriptionTier."""

    name: str = Field(..., min_length=1, max_length=100)
    slug: str = Field(..., max_length=50)
    description: str | None = None
    applies_to: Literal["district", "school"]
    pricing_monthly_pkr: int = Field(default=0, ge=0)
    caps: dict[str, Any] | None = None


class SubscriptionStateRead(BaseModel):
    """Own-scope subscription state at launch (always no_subscription while the table is empty)."""

    status: Literal["no_subscription"]
    subscriber_type: Literal["district", "school"] | None = None
    subscriber_id: str | None = None
    upgrade_allowed: bool = True
    inherited_from_district: bool = False


class SubscriptionUpgradeRead(BaseModel):
    """Launch placeholder: Upgrade never inserts a subscriptions row."""

    coming_soon: bool = True
    upgrade_allowed: bool = True


class SubscriptionTierUpdate(BaseModel):
    """Payload for updating a SubscriptionTier (all fields optional)."""

    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = None
    pricing_monthly_pkr: int | None = Field(default=None, ge=0)
    caps: dict[str, Any] | None = None
    is_active: bool | None = None
