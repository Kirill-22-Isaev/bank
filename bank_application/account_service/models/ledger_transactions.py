import uuid
from enum import Enum

from sqlalchemy import CheckConstraint, ForeignKey
from sqlalchemy import Enum as SQLAEnum
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
)

from account_service.models.base import Base


class LedgerTransactionOperationType(str, Enum):
    TRANSFER = "TRANSFER"
    TRANSFER_REVERSAL = "TRANSFER_REVERSAL"
    DEPOSIT = "DEPOSIT"
    WITHDRAWAL = "WITHDRAWAL"


class LedgerTransaction(Base):
    __table_args__ = (
        CheckConstraint(
            """
        (operation_type = 'TRANSFER_REVERSAL' AND reverses_transaction_id IS NOT NULL) 
        OR 
        (operation_type != 'TRANSFER_REVERSAL' AND reverses_transaction_id IS NULL) 
        """,
            name="reversal_reference_consistency",
        ),
        CheckConstraint(
            "reverses_transaction_id IS NULL OR reverses_transaction_id != id",
            name="no_self_reversal",
        ),
    )

    reference_id: Mapped[uuid.UUID] = mapped_column(
        nullable=False,
        unique=True,
    )  # идентификатор бизнес-операции, к которой относится конкретная запись в ledger
    reverses_transaction_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("ledger_transactions.id"),
        nullable=True,
        unique=True,
    )
    operation_type: Mapped[LedgerTransactionOperationType] = mapped_column(
        SQLAEnum(
            LedgerTransactionOperationType,
            name="ledger_transaction_operation_type",
        ),
        nullable=False,
    )
