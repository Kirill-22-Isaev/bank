"""Create ledger transactions table

Revision ID: 1341038da6aa
Revises: 887fe5d4fbc7
Create Date: 2026-12-21 15:16:01.809355

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "1341038da6aa"
down_revision: Union[str, Sequence[str], None] = "887fe5d4fbc7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "ledger_transactions",
        sa.Column("reference_id", sa.Uuid(), nullable=False),
        sa.Column("reverses_transaction_id", sa.Uuid(), nullable=True),
        sa.Column(
            "operation_type",
            sa.Enum(
                "TRANSFER",
                "TRANSFER_REVERSAL",
                "DEPOSIT",
                "WITHDRAWAL",
                name="ledger_transaction_operation_type",
            ),
            nullable=False,
        ),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "\n        (operation_type = 'TRANSFER_REVERSAL' AND reverses_transaction_id IS NOT NULL) \n        OR \n        (operation_type != 'TRANSFER_REVERSAL' AND reverses_transaction_id IS NULL) \n        ",
            name=op.f("ck_ledger_transactions_reversal_reference_consistency"),
        ),
        sa.CheckConstraint(
            "reverses_transaction_id IS NULL OR reverses_transaction_id != id",
            name=op.f("ck_ledger_transactions_no_self_reversal"),
        ),
        sa.ForeignKeyConstraint(
            ["reverses_transaction_id"],
            ["ledger_transactions.id"],
            name=op.f(
                "fk_ledger_transactions_reverses_transaction_id_ledger_transactions"
            ),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ledger_transactions")),
        sa.UniqueConstraint(
            "reference_id", name=op.f("uq_ledger_transactions_reference_id")
        ),
        sa.UniqueConstraint(
            "reverses_transaction_id",
            name=op.f("uq_ledger_transactions_reverses_transaction_id"),
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("ledger_transactions")
    sa.Enum(name="ledger_transaction_operation_type").drop(
        op.get_bind(), checkfirst=True
    )
