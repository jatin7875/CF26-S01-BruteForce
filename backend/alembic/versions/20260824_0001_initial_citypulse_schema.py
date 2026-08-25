"""initial citypulse schema

Revision ID: 20260824_0001
Revises:
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20260824_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("users", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("user_id", sa.String(40), nullable=False), sa.Column("username", sa.String(80), nullable=False), sa.Column("email", sa.String(255), nullable=False), sa.Column("password_hash", sa.String(255), nullable=False), sa.Column("role", sa.String(20), nullable=False), sa.Column("is_active", sa.Boolean(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False), sa.UniqueConstraint("user_id"), sa.UniqueConstraint("username"), sa.UniqueConstraint("email"))
    for col in ("user_id", "username", "email", "role"): op.create_index(f"ix_users_{col}", "users", [col])
    op.create_table("events", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("event_id", sa.String(60), nullable=False, unique=True), sa.Column("event_type", sa.String(100), nullable=False), sa.Column("category", sa.String(40), nullable=False), sa.Column("source", sa.String(120), nullable=False), sa.Column("event_time", sa.DateTime(timezone=True), nullable=False), sa.Column("received_at", sa.DateTime(timezone=True), nullable=False), sa.Column("latitude", sa.Float(), nullable=False), sa.Column("longitude", sa.Float(), nullable=False), sa.Column("location_name", sa.String(160), nullable=False), sa.Column("severity", sa.String(20), nullable=False), sa.Column("schema_version", sa.Integer(), nullable=False), sa.Column("correlation_id", sa.String(60)), sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False), sa.Column("status", sa.String(30), nullable=False), sa.Column("is_duplicate", sa.Boolean(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    for col in ("event_time", "event_type", "category", "source", "correlation_id", "severity", "status"): op.create_index(f"ix_events_{col}", "events", [col])
    op.create_table("incidents", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("incident_id", sa.String(60), nullable=False, unique=True), sa.Column("title", sa.String(180), nullable=False), sa.Column("description", sa.Text()), sa.Column("severity_score", sa.Integer(), nullable=False), sa.Column("severity_level", sa.String(20), nullable=False), sa.Column("status", sa.String(30), nullable=False), sa.Column("latitude", sa.Float(), nullable=False), sa.Column("longitude", sa.Float(), nullable=False), sa.Column("location_name", sa.String(160), nullable=False), sa.Column("first_event_time", sa.DateTime(timezone=True), nullable=False), sa.Column("last_event_time", sa.DateTime(timezone=True), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    for col in ("status", "severity_level"): op.create_index(f"ix_incidents_{col}", "incidents", [col])
    op.create_table("services", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("service_id", sa.String(60), nullable=False, unique=True), sa.Column("name", sa.String(140), nullable=False), sa.Column("category", sa.String(60), nullable=False), sa.Column("status", sa.String(30), nullable=False), sa.Column("subscribed_categories", postgresql.JSONB(astext_type=sa.Text()), nullable=False), sa.Column("consumer_lag", sa.Integer()), sa.Column("delivered_count", sa.Integer(), nullable=False), sa.Column("pending_count", sa.Integer(), nullable=False), sa.Column("failed_count", sa.Integer(), nullable=False), sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index("ix_services_status", "services", ["status"])
    op.create_table("incident_events", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("incident_id", sa.Integer(), sa.ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False), sa.Column("event_id", sa.Integer(), sa.ForeignKey("events.id", ondelete="CASCADE"), nullable=False), sa.Column("linked_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False), sa.UniqueConstraint("incident_id", "event_id", name="uq_incident_event_link"))
    op.create_index("ix_incident_events_incident_id", "incident_events", ["incident_id"]); op.create_index("ix_incident_events_event_id", "incident_events", ["event_id"])
    op.create_table("deliveries", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("delivery_id", sa.String(70), nullable=False, unique=True), sa.Column("event_id", sa.Integer(), sa.ForeignKey("events.id", ondelete="SET NULL")), sa.Column("incident_id", sa.Integer(), sa.ForeignKey("incidents.id", ondelete="CASCADE")), sa.Column("target_service_id", sa.Integer(), sa.ForeignKey("services.id"), nullable=False), sa.Column("status", sa.String(30), nullable=False), sa.Column("attempt_time", sa.DateTime(timezone=True), nullable=False), sa.Column("delivered_at", sa.DateTime(timezone=True)), sa.Column("attempt_count", sa.Integer(), nullable=False), sa.Column("error_message", sa.Text()), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    for col in ("delivery_id", "event_id", "incident_id", "target_service_id", "status"): op.create_index(f"ix_deliveries_{col}", "deliveries", [col])


def downgrade() -> None:
    op.drop_table("deliveries"); op.drop_table("incident_events"); op.drop_table("services"); op.drop_table("incidents"); op.drop_table("events"); op.drop_table("users")
