"""Cross-tenant auth identity tables (public schema) — M-24 T-279."""

from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import AuditMixin, Base, _uuid7


class AuthTenantType(str, enum.Enum):
    SCHOOL = "school"
    INDEPENDENT = "independent"


class AuthEmailTokenPurpose(str, enum.Enum):
    VERIFY_EMAIL = "verify_email"
    RESET_PASSWORD = "reset_password"


class AuthIdentity(AuditMixin, Base):
    """Global login identity: one normalized email maps to one tenant."""

    __tablename__ = "auth_identities"
    __table_args__ = (
        Index("ix_auth_identities_subject", "subject", unique=True),
        Index("ix_auth_identities_email", "email", unique=True),
        {"schema": "public"},
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid7)
    subject: Mapped[str] = mapped_column(String(36), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str | None] = mapped_column(String(512), nullable=True)
    tenant_type: Mapped[AuthTenantType] = mapped_column(
        SAEnum(
            AuthTenantType,
            name="auth_identities_tenant_type_enum",
            schema="public",
            native_enum=True,
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(nullable=False, default=True)
    email_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    password_changed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class AuthEmailToken(AuditMixin, Base):
    """Single-use email action tokens (stored hashed)."""

    __tablename__ = "auth_email_tokens"
    __table_args__ = (
        Index("ix_auth_email_tokens_hash", "token_hash", unique=True),
        Index("ix_auth_email_tokens_identity_id", "identity_id"),
        {"schema": "public"},
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid7)
    identity_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("public.auth_identities.id", ondelete="CASCADE"),
        nullable=False,
    )
    purpose: Mapped[AuthEmailTokenPurpose] = mapped_column(
        SAEnum(
            AuthEmailTokenPurpose,
            name="auth_email_tokens_purpose_enum",
            schema="public",
        ),
        nullable=False,
    )
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
