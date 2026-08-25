"""add Phase 4 intelligence, provenance, and recovery metadata

Revision ID: 20260824_0003
Revises: 20260824_0002
Create Date: 2026-08-24
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260824_0003"
down_revision: str | None = "20260824_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("events", sa.Column("sequence_number", sa.BigInteger(), nullable=True))
    op.add_column("events", sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False))
    op.add_column("events", sa.Column("is_late", sa.Boolean(), server_default=sa.false(), nullable=False))
    op.add_column("events", sa.Column("lateness_seconds", sa.Float(), server_default="0", nullable=False))
    op.add_column("events", sa.Column("processing_duration_ms", sa.Float(), nullable=True))
    op.add_column("events", sa.Column("correlation_score", sa.Integer(), nullable=True))
    op.add_column("events", sa.Column("correlation_reasons", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False))
    op.create_index("ix_events_is_late", "events", ["is_late"])

    op.add_column("incidents", sa.Column("incident_type", sa.String(length=100), nullable=True))
    op.add_column("incidents", sa.Column("severity_contributors", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False))
    op.create_index("ix_incidents_incident_type", "incidents", ["incident_type"])

    op.add_column("incident_events", sa.Column("correlation_score", sa.Integer(), nullable=True))
    op.add_column("incident_events", sa.Column("correlation_reasons", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False))

    op.add_column("deliveries", sa.Column("recovered_at", sa.DateTime(timezone=True), nullable=True))
    op.create_unique_constraint("uq_delivery_incident_service", "deliveries", ["incident_id", "target_service_id"])

    op.create_table(
        "event_provenance",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("event_id", sa.String(length=60), nullable=False),
        sa.Column("incident_id", sa.String(length=60), nullable=True),
        sa.Column("stage", sa.String(length=80), nullable=False),
        sa.Column("component", sa.String(length=120), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("duration_ms", sa.Float(), nullable=True),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("kafka_topic", sa.String(length=120), nullable=True),
        sa.Column("kafka_partition", sa.Integer(), nullable=True),
        sa.Column("kafka_offset", sa.BigInteger(), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_event_provenance")),
    )
    op.create_index("ix_event_provenance_event_id", "event_provenance", ["event_id"])
    op.create_index("ix_event_provenance_event_timestamp", "event_provenance", ["event_id", "timestamp"])
    op.create_index("ix_event_provenance_incident_id", "event_provenance", ["incident_id"])

    op.create_table(
        "duplicate_observations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("event_id", sa.String(length=60), nullable=False),
        sa.Column("source", sa.String(length=120), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("kafka_topic", sa.String(length=120), nullable=True),
        sa.Column("kafka_partition", sa.Integer(), nullable=True),
        sa.Column("kafka_offset", sa.BigInteger(), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_duplicate_observations")),
    )
    op.create_index("ix_duplicate_observations_event_id", "duplicate_observations", ["event_id"])
    op.create_index("ix_duplicate_observations_observed_at", "duplicate_observations", ["observed_at"])
    op.create_index("ix_duplicate_observations_event_time", "duplicate_observations", ["event_id", "observed_at"])


def downgrade() -> None:
    op.drop_index("ix_duplicate_observations_event_time", table_name="duplicate_observations")
    op.drop_index("ix_duplicate_observations_observed_at", table_name="duplicate_observations")
    op.drop_index("ix_duplicate_observations_event_id", table_name="duplicate_observations")
    op.drop_table("duplicate_observations")
    op.drop_index("ix_event_provenance_incident_id", table_name="event_provenance")
    op.drop_index("ix_event_provenance_event_timestamp", table_name="event_provenance")
    op.drop_index("ix_event_provenance_event_id", table_name="event_provenance")
    op.drop_table("event_provenance")
    op.drop_constraint("uq_delivery_incident_service", "deliveries", type_="unique")
    op.drop_column("deliveries", "recovered_at")
    op.drop_column("incident_events", "correlation_reasons")
    op.drop_column("incident_events", "correlation_score")
    op.drop_index("ix_incidents_incident_type", table_name="incidents")
    op.drop_column("incidents", "severity_contributors")
    op.drop_column("incidents", "incident_type")
    op.drop_index("ix_events_is_late", table_name="events")
    op.drop_column("events", "correlation_reasons")
    op.drop_column("events", "correlation_score")
    op.drop_column("events", "processing_duration_ms")
    op.drop_column("events", "lateness_seconds")
    op.drop_column("events", "is_late")
    op.drop_column("events", "metadata")
    op.drop_column("events", "sequence_number")
