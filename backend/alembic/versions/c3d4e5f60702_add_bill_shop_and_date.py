"""add bill shop_name and bill_date

Revision ID: c3d4e5f60702
Revises: b2c3d4e5f601
Create Date: 2026-12-02 00:35:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c3d4e5f60702"
down_revision: str | Sequence[str] | None = "b2c3d4e5f601"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("bills", sa.Column("shop_name", sa.String(length=255), nullable=True))
    op.add_column("bills", sa.Column("bill_date", sa.Date(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("bills", "bill_date")
    op.drop_column("bills", "shop_name")
