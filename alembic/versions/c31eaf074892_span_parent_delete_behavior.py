"""Avoid cascading a span deletion through its child before ORM cleanup.

Revision ID: c31eaf074892
Revises: b2c41d8a7f10
Create Date: 2026-12-18
"""
from alembic import op


revision = "c31eaf074892"
down_revision = "b2c41d8a7f10"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("spans_parent_span_id_fkey", "spans", type_="foreignkey")
    op.create_foreign_key(
        "spans_parent_span_id_fkey", "spans", "spans", ["parent_span_id"], ["id"], ondelete="SET NULL"
    )


def downgrade() -> None:
    op.drop_constraint("spans_parent_span_id_fkey", "spans", type_="foreignkey")
    op.create_foreign_key(
        "spans_parent_span_id_fkey", "spans", "spans", ["parent_span_id"], ["id"], ondelete="CASCADE"
    )
