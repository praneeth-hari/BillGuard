"""add generic form and unit columns

Revision ID: b2c3d4e5f601
Revises: ae7280f43862
Create Date: 2026-12-01 23:58:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b2c3d4e5f601"
down_revision: str | Sequence[str] | None = "ae7280f43862"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("generics", sa.Column("form", sa.String(length=64), nullable=True))
    op.add_column("generics", sa.Column("units_per_pack", sa.Integer(), nullable=True))
    op.add_column("generics", sa.Column("unit_type", sa.String(length=32), nullable=True))
    op.add_column(
        "generics",
        sa.Column("mrp_per_unit", sa.Numeric(precision=12, scale=4), nullable=True),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("generics", "mrp_per_unit")
    op.drop_column("generics", "unit_type")
    op.drop_column("generics", "units_per_pack")
    op.drop_column("generics", "form")
