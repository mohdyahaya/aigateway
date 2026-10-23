
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    func,
    Text,
)

from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class CustomerAccount(Base):
    __tablename__ = "customer_accounts"
    __table_args__ = {"schema": "app"}

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
    )
    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class ProviderConnection(Base):
    __tablename__ = "provider_connections"
    __table_args__ = (
        CheckConstraint(
            "access_mode IN ('opada_managed', 'byok')",
            name="ck_provider_connection_access_mode",
        ),
        CheckConstraint(
            "(access_mode = 'opada_managed' AND customer_id IS NULL) "
            "OR (access_mode = 'byok' AND customer_id IS NOT NULL)",
            name="ck_provider_connection_owner",
        ),
        CheckConstraint(
            "provider_id IN ('openai', 'anthropic', 'google')",
            name="ck_provider_connection_provider",
        ),
        {"schema": "app"},
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )
    customer_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("app.customer_accounts.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    provider_id: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )
    access_mode: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )
    is_enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    encrypted_api_key: Mapped[str | None] = mapped_column(
    Text,
    nullable=True,
)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class UsageRecord(Base):
    __tablename__ = "usage_records"
    __table_args__ = {"schema": "app"}

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    customer_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("app.customer_accounts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    provider_id: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    model_id: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    success: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
    )

    status_code: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    simulated: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )
