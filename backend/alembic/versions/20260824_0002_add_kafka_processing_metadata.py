"""add kafka processing metadata

Revision ID: 20260824_0002
Revises: 20260824_0001
"""

from alembic import op
import sqlalchemy as sa

revision = "20260824_0002"
down_revision = "20260824_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("events", sa.Column("kafka_topic", sa.String(length=120), nullable=True))
    op.add_column("events", sa.Column("kafka_partition", sa.Integer(), nullable=True))
    op.add_column("events", sa.Column("kafka_offset", sa.BigInteger(), nullable=True))
    op.add_column("events", sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_events_processed_at", "events", ["processed_at"])


def downgrade() -> None:
    op.drop_index("ix_events_processed_at", table_name="events")
    op.drop_column("events", "processed_at")
    op.drop_column("events", "kafka_offset")
    op.drop_column("events", "kafka_partition")
    op.drop_column("events", "kafka_topic")
