import uuid
from datetime import datetime
from decimal import Decimal
from enum import Enum

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    text,
)
from sqlalchemy import Enum as SQLAEnum
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
)

from account_service.models.base import Base


class BankAccountStatus(str, Enum):
    ACTIVE = "ACTIVE"
    FROZEN = "FROZEN"
    CLOSED = "CLOSED"


class BankAccount(Base):
    __table_args__ = (
        CheckConstraint(
            "balance >= 0",
            name="positive_balance",
        ),
    )

    account_number: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        unique=True,
    )
    balance: Mapped[Decimal] = mapped_column(
        Numeric(19, 4),
        nullable=False,
        default=Decimal(0),
        server_default=text("0"),
    )
    status: Mapped[BankAccountStatus] = mapped_column(
        SQLAEnum(BankAccountStatus),
        index=True,
        nullable=False,
        default=BankAccountStatus.ACTIVE,
    )
    owner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "users.id",
            ondelete="RESTRICT",
        ),
        index=True,
        nullable=False,
    )
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
