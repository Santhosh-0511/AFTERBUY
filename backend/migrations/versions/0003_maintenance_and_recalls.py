"""Add maintenance schedules, maintenance records, and recall alerts

Revision ID: 0003_maintenance_and_recalls
Revises: 0002_mvp_core_tables
Create Date: 2026-12-22
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0003_maintenance_and_recalls"
down_revision: Union[str, None] = "0002_mvp_core_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "maintenance_schedules",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("purchase_item_id", sa.Uuid(), nullable=False),
        sa.Column("maintenance_type", sa.String(length=160), nullable=False),
        sa.Column("interval_days", sa.Integer(), nullable=False),
        sa.Column("next_due_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_reference", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["purchase_item_id"], ["purchase_items.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_maintenance_schedules_user_id", "maintenance_schedules", ["user_id"])
    op.create_index(
        "ix_maintenance_schedules_purchase_item_id",
        "maintenance_schedules",
        ["purchase_item_id"],
    )

    op.create_table(
        "maintenance_records",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("purchase_item_id", sa.Uuid(), nullable=False),
        sa.Column("service_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("service_type", sa.String(length=160), nullable=False),
        sa.Column("service_provider", sa.String(length=200), nullable=True),
        sa.Column("cost_minor", sa.BigInteger(), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["purchase_item_id"], ["purchase_items.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_maintenance_records_user_id", "maintenance_records", ["user_id"])
    op.create_index(
        "ix_maintenance_records_purchase_item_id",
        "maintenance_records",
        ["purchase_item_id"],
    )

    op.create_table(
        "recall_alerts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("purchase_item_id", sa.Uuid(), nullable=False),
        sa.Column("brand", sa.String(length=120), nullable=False),
        sa.Column("model_number", sa.String(length=160), nullable=True),
        sa.Column("recall_title", sa.String(length=300), nullable=False),
        sa.Column("official_url", sa.String(length=500), nullable=True),
        sa.Column("match_confidence", sa.String(length=30), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["purchase_item_id"], ["purchase_items.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_recall_alerts_user_id", "recall_alerts", ["user_id"])
    op.create_index("ix_recall_alerts_purchase_item_id", "recall_alerts", ["purchase_item_id"])


def downgrade() -> None:
    op.drop_table("recall_alerts")
    op.drop_table("maintenance_records")
    op.drop_table("maintenance_schedules")
