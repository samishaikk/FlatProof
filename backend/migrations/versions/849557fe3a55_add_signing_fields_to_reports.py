"""add signing fields to reports

Revision ID: 849557fe3a55
Revises: 953262cfd596
Create Date: 2026-12-14 20:53:34.457455

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '849557fe3a55'
down_revision: Union[str, Sequence[str], None] = '953262cfd596'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("reports", sa.Column("tenant_name", sa.String(length=100), nullable=True))
    op.add_column("reports", sa.Column("tenant_signed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("reports", sa.Column("landlord_name", sa.String(length=100), nullable=True))
    op.add_column("reports", sa.Column("share_token", sa.String(length=64), nullable=True))
    op.add_column("reports", sa.Column("content_hash", sa.String(length=64), nullable=True))
    op.create_unique_constraint(op.f("uq_reports_share_token"), "reports", ["share_token"])
    op.alter_column(
        "reports", "status",
        existing_type=sa.String(length=10), type_=sa.String(length=20), existing_nullable=False,
    )

    # autogenerate doesn't notice changed CHECK constraints, so this part is written by hand
    op.drop_constraint(op.f("ck_reports_status"), "reports", type_="check")
    op.create_check_constraint(
        op.f("ck_reports_status"), "reports", "status IN ('draft', 'awaiting_landlord', 'signed')"
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_reports_status"), "reports", type_="check")
    op.create_check_constraint(op.f("ck_reports_status"), "reports", "status IN ('draft', 'signed')")
    op.alter_column(
        "reports", "status",
        existing_type=sa.String(length=20), type_=sa.String(length=10), existing_nullable=False,
    )
    op.drop_constraint(op.f("uq_reports_share_token"), "reports", type_="unique")
    op.drop_column("reports", "content_hash")
    op.drop_column("reports", "share_token")
    op.drop_column("reports", "landlord_name")
    op.drop_column("reports", "tenant_signed_at")
    op.drop_column("reports", "tenant_name")