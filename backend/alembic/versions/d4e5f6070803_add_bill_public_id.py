"""add unguessable bill public_id

Revision ID: d4e5f6070803
Revises: c3d4e5f60702
Create Date: 2026-12-08 12:00:00.000000

"""
import secrets
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d4e5f6070803"
down_revision: str | Sequence[str] | None = "c3d4e5f60702"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add bills.public_id, fill it for existing rows, then make it required and unique."""
    op.add_column("bills", sa.Column("public_id", sa.String(length=32), nullable=True))

    conn = op.get_bind()
    bills = sa.table("bills", sa.column("id", sa.Integer), sa.column("public_id", sa.String))
    for (bill_id,) in conn.execute(sa.select(bills.c.id)).fetchall():
        conn.execute(
            bills.update()
            .where(bills.c.id == bill_id)
            .values(public_id=secrets.token_urlsafe(16))
        )

    with op.batch_alter_table("bills") as batch:
        batch.alter_column("public_id", existing_type=sa.String(length=32), nullable=False)
        batch.create_index("ix_bills_public_id", ["public_id"], unique=True)


def downgrade() -> None:
    """Remove bills.public_id."""
    with op.batch_alter_table("bills") as batch:
        batch.drop_index("ix_bills_public_id")
        batch.drop_column("public_id")
