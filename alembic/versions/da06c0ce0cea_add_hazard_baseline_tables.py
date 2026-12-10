"""add hazard baseline tables

Revision ID: da06c0ce0cea
Revises: 
Create Date: 2026-12-10 22:42:00.719044

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'da06c0ce0cea'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "hazard_baselines",
        sa.Column("id", sa.Integer, sa.Identity(always=True), primary_key=True),
        sa.Column("lake_id", sa.Integer,
                  sa.ForeignKey("lakes.id", ondelete="CASCADE"),
                  nullable=False, unique=True),
        sa.Column("source_run_id", sa.Text,
                  sa.ForeignKey("runs.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "baseline_ranges",
        sa.Column("baseline_id", sa.Integer,
                  sa.ForeignKey("hazard_baselines.id", ondelete="CASCADE"),
                  primary_key=True),
        sa.Column("index_name", sa.Text, primary_key=True),
        sa.Column("min_value", sa.Double, nullable=False),
        sa.Column("max_value", sa.Double, nullable=False),
        sa.CheckConstraint("max_value > min_value", name="ck_range_max_gt_min"),
    )

    op.create_table(
        "baseline_cuts",
        sa.Column("baseline_id", sa.Integer,
                  sa.ForeignKey("hazard_baselines.id", ondelete="CASCADE"),
                  primary_key=True),
        sa.Column("side", sa.Text, primary_key=True),
        sa.Column("cut1", sa.Double, nullable=False),
        sa.Column("cut2", sa.Double, nullable=False),
        sa.Column("cut3", sa.Double, nullable=False),
        sa.Column("cut4", sa.Double, nullable=False),
        sa.CheckConstraint("side IN ('glacier', 'lake')", name="ck_cuts_side"),
        sa.CheckConstraint("cut1 < cut2 AND cut2 < cut3 AND cut3 < cut4",
                           name="ck_cuts_ascending"),
    )


def downgrade() -> None:
    op.drop_table("baseline_cuts")
    op.drop_table("baseline_ranges")
    op.drop_table("hazard_baselines")
