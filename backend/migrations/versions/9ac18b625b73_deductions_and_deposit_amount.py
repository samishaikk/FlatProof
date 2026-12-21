"""deductions and deposit amount

Revision ID: 9ac18b625b73
Revises: 849557fe3a55
Create Date: 2026-12-21 10:49:09.775081

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9ac18b625b73'
down_revision: Union[str, Sequence[str], None] = '849557fe3a55'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "deductions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("report_id", sa.Integer(), nullable=False),
        sa.Column("room_id", sa.Integer(), nullable=False),
        sa.Column("photo_id", sa.Integer(), nullable=False),
        sa.Column("description", sa.String(length=200), nullable=False),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=10), server_default="proposed", nullable=False),
        sa.Column("tenant_comment", sa.Text(), server_default="", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("amount > 0", name=op.f("ck_deductions_amount_positive")),
        sa.CheckConstraint("status IN ('proposed', 'accepted', 'disputed')", name=op.f("ck_deductions_status")),
        sa.ForeignKeyConstraint(
            ["photo_id"], ["photos.id"], name=op.f("fk_deductions_photo_id_photos"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["report_id"], ["reports.id"], name=op.f("fk_deductions_report_id_reports"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["room_id"], ["rooms.id"], name=op.f("fk_deductions_room_id_rooms"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_deductions")),
    )
    op.create_index(op.f("ix_deductions_report_id"), "deductions", ["report_id"])
    op.add_column("flats", sa.Column("deposit_amount", sa.Integer(), nullable=True))

    op.create_check_constraint(op.f("ck_flats_deposit_amount_not_negative"), "flats", "deposit_amount >= 0")


def downgrade() -> None:
    op.drop_constraint(op.f("ck_flats_deposit_amount_not_negative"), "flats", type_="check")
    op.drop_column("flats", "deposit_amount")
    op.drop_index(op.f("ix_deductions_report_id"), table_name="deductions")
    op.drop_table("deductions")
