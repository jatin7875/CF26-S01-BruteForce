"""add Phase 5 security, replay, dead-letter, and load evidence tables

Revision ID: 20260824_0005
Revises: 20260824_0004
Create Date: 2026-08-24
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260824_0005"
down_revision: str | None = "20260824_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("actor_username", sa.String(length=80), nullable=False),
        sa.Column("actor_role", sa.String(length=20), nullable=False),
        sa.Column("action", sa.String(length=80), nullable=False),
        sa.Column("resource_type", sa.String(length=60), nullable=False),
        sa.Column("resource_id", sa.String(length=120), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("request_id", sa.String(length=80), nullable=True),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_audit_logs")),
    )
    op.create_index("ix_audit_logs_timestamp", "audit_logs", ["timestamp"])
    op.create_index("ix_audit_logs_actor_action", "audit_logs", ["actor_username", "action"])

    op.create_table(
        "producer_credentials",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("producer_id", sa.String(length=80), nullable=False),
        sa.Column("name", sa.String(length=140), nullable=False),
        sa.Column("key_hash", sa.String(length=64), nullable=False),
        sa.Column("source", sa.String(length=120), nullable=False),
        sa.Column("service_id", sa.String(length=60), nullable=True),
        sa.Column("allowed_categories", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
        sa.Column("rate_limit_per_minute", sa.Integer(), server_default="1200", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_producer_credentials")),
        sa.UniqueConstraint("producer_id", name=op.f("uq_producer_credentials_producer_id")),
        sa.UniqueConstraint("key_hash", name=op.f("uq_producer_credentials_key_hash")),
    )
    op.create_index("ix_producer_credentials_source", "producer_credentials", ["source"])

    op.create_table(
        "replay_sessions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("replay_id", sa.String(length=70), nullable=False),
        sa.Column("incident_id", sa.String(length=60), nullable=False),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("speed", sa.Float(), server_default="1", nullable=False),
        sa.Column("status", sa.String(length=20), server_default="READY", nullable=False),
        sa.Column("current_index", sa.Integer(), server_default="0", nullable=False),
        sa.Column("total_events", sa.Integer(), server_default="0", nullable=False),
        sa.Column("current_event_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", sa.String(length=80), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("paused_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_replay_sessions")),
        sa.UniqueConstraint("replay_id", name=op.f("uq_replay_sessions_replay_id")),
    )
    op.create_index("ix_replay_sessions_incident_created", "replay_sessions", ["incident_id", "created_at"])
    op.create_index("ix_replay_sessions_status", "replay_sessions", ["status"])

    op.create_table(
        "load_test_runs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("run_id", sa.String(length=70), nullable=False),
        sa.Column("scenario", sa.String(length=40), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="COMPLETED", nullable=False),
        sa.Column("virtual_users", sa.Integer(), nullable=False),
        sa.Column("consumer_count", sa.Integer(), server_default="1", nullable=False),
        sa.Column("duration_seconds", sa.Float(), nullable=False),
        sa.Column("requests_per_second", sa.Float(), nullable=False),
        sa.Column("average_latency_ms", sa.Float(), nullable=False),
        sa.Column("p95_latency_ms", sa.Float(), nullable=False),
        sa.Column("error_rate", sa.Float(), nullable=False),
        sa.Column("processed_per_second", sa.Float(), nullable=False),
        sa.Column("consumer_lag", sa.Integer(), nullable=False),
        sa.Column("duplicate_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("samples", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
        sa.Column("notes", sa.String(length=500), nullable=True),
        sa.Column("created_by", sa.String(length=80), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_load_test_runs")),
        sa.UniqueConstraint("run_id", name=op.f("uq_load_test_runs_run_id")),
    )
    op.create_index("ix_load_test_runs_scenario_started", "load_test_runs", ["scenario", "started_at"])

    op.create_table(
        "rejected_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("event_id", sa.String(length=60), nullable=True),
        sa.Column("producer_id", sa.String(length=80), nullable=True),
        sa.Column("reason", sa.String(length=300), nullable=False),
        sa.Column("rejected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("request_id", sa.String(length=80), nullable=True),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_rejected_events")),
    )
    op.create_index("ix_rejected_events_rejected_at", "rejected_events", ["rejected_at"])

    op.create_table(
        "dead_letter_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("event_id", sa.String(length=60), nullable=True),
        sa.Column("reason", sa.String(length=500), nullable=False),
        sa.Column("original_topic", sa.String(length=120), nullable=False),
        sa.Column("original_partition", sa.Integer(), nullable=False),
        sa.Column("original_offset", sa.BigInteger(), nullable=False),
        sa.Column("failed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_dead_letter_events")),
    )
    op.create_index("ix_dead_letter_events_failed_at", "dead_letter_events", ["failed_at"])

    op.create_index("ix_incidents_last_event_time", "incidents", ["last_event_time"])
    op.create_index("ix_deliveries_status_service", "deliveries", ["status", "target_service_id"])


def downgrade() -> None:
    op.drop_index("ix_deliveries_status_service", table_name="deliveries")
    op.drop_index("ix_incidents_last_event_time", table_name="incidents")
    op.drop_index("ix_dead_letter_events_failed_at", table_name="dead_letter_events")
    op.drop_table("dead_letter_events")
    op.drop_index("ix_rejected_events_rejected_at", table_name="rejected_events")
    op.drop_table("rejected_events")
    op.drop_index("ix_load_test_runs_scenario_started", table_name="load_test_runs")
    op.drop_table("load_test_runs")
    op.drop_index("ix_replay_sessions_status", table_name="replay_sessions")
    op.drop_index("ix_replay_sessions_incident_created", table_name="replay_sessions")
    op.drop_table("replay_sessions")
    op.drop_index("ix_producer_credentials_source", table_name="producer_credentials")
    op.drop_table("producer_credentials")
    op.drop_index("ix_audit_logs_actor_action", table_name="audit_logs")
    op.drop_index("ix_audit_logs_timestamp", table_name="audit_logs")
    op.drop_table("audit_logs")
