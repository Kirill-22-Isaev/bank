"""Create bank account table

Revision ID: c194d70c3d83
Revises: 46cd2836970d
Create Date: 2026-12-21 13:14:57.568271

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "c194d70c3d83"
down_revision: Union[str, Sequence[str], None] = "46cd2836970d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "bank_accounts",
        sa.Column("account_number", sa.String(length=20), nullable=False),
        sa.Column(
            "balance",
            sa.Numeric(precision=19, scale=4),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.Enum("ACTIVE", "FROZEN", "CLOSED", name="bankaccountstatus"),
            nullable=False,
        ),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "balance >= 0", name=op.f("ck_bank_accounts_positive_balance")
        ),
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["users.id"],
            name=op.f("fk_bank_accounts_owner_id_users"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_bank_accounts")),
        sa.UniqueConstraint(
            "account_number", name=op.f("uq_bank_accounts_account_number")
        ),
    )
    op.create_index(
        op.f("ix_bank_accounts_owner_id"), "bank_accounts", ["owner_id"], unique=False
    )
    op.create_index(
        op.f("ix_bank_accounts_status"), "bank_accounts", ["status"], unique=False
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f("ix_bank_accounts_status"), table_name="bank_accounts")
    op.drop_index(op.f("ix_bank_accounts_owner_id"), table_name="bank_accounts")
    op.drop_table("bank_accounts")
    sa.Enum(name="bankaccountstatus").drop(op.get_bind(), checkfirst=True)
