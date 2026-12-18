"""Add trace association to events and observability query indexes.

Revision ID: b2c41d8a7f10
Revises: d9afd1c311f5
Create Date: 2026-12-18
"""
from alembic import op
import sqlalchemy as sa


revision = "b2c41d8a7f10"
down_revision = "d9afd1c311f5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("events", sa.Column("trace_id", sa.UUID(), nullable=True))
    op.create_foreign_key(
        "fk_events_trace_id_traces", "events", "traces", ["trace_id"], ["id"], ondelete="SET NULL"
    )
    op.create_index("ix_events_trace_id", "events", ["trace_id"])
    op.create_index("ix_traces_app_start", "traces", ["application_id", "start_time"])
    op.create_index("ix_logs_trace_id", "logs", ["trace_id"])
    op.create_index("ix_incidents_trace_id", "incidents", ["trace_id"])


def downgrade() -> None:
    op.drop_index("ix_incidents_trace_id", table_name="incidents")
    op.drop_index("ix_logs_trace_id", table_name="logs")
    op.drop_index("ix_traces_app_start", table_name="traces")
    op.drop_index("ix_events_trace_id", table_name="events")
    op.drop_constraint("fk_events_trace_id_traces", "events", type_="foreignkey")
    op.drop_column("events", "trace_id")
