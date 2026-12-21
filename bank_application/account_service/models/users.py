from datetime import date
from enum import Enum

from sqlalchemy import (
    CheckConstraint,
    Index,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy import Enum as SQLAEnum
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
)

from account_service.models.base import Base


class UserStatus(str, Enum):
    PENDING_VERIFICATION = "PENDING_VERIFICATION"
    ACTIVE = "ACTIVE"
    BLOCKED = "BLOCKED"


class User(Base):
    __table_args__ = (
        UniqueConstraint(
            "passport_series",
            "passport_number",
        ),
        CheckConstraint(
            r"phone ~ '^\+[1-9]\d{1,14}$'",
            name="phone_number_constraint",
        ),
        CheckConstraint(
            "dob<=CURRENT_DATE",
            name="dob_constraint",
        ),
        Index(
            "uq_users_email_lower",
            text("lower(email)"),
            unique=True,
        ),
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    surname: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    patronymic: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    hashed_password: Mapped[str] = mapped_column(nullable=False)
    dob: Mapped[date] = mapped_column(nullable=False)
    address: Mapped[str] = mapped_column(nullable=False)
    email: Mapped[str] = mapped_column(
        String(254),
        nullable=False,
    )
    is_email_verified: Mapped[bool] = mapped_column(
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    passport_series: Mapped[str] = mapped_column(
        String(4),
        nullable=False,
    )
    passport_number: Mapped[str] = mapped_column(
        String(6),
        nullable=False,
    )
    phone: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        unique=True,
    )
    status: Mapped[UserStatus] = mapped_column(
        SQLAEnum(UserStatus),
        nullable=False,
        default=UserStatus.PENDING_VERIFICATION,
    )
