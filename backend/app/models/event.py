from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import BigInteger, Boolean, DateTime, Float, Index, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class Event(TimestampMixin, Base):
    __tablename__ = "events"
    __table_args__ = (
        Index("ix_events_event_time", "event_time"), Index("ix_events_event_type", "event_type"),
        Index("ix_events_category", "category"), Index("ix_events_source", "source"),
        Index("ix_events_correlation_id", "correlation_id"),
        Index("ix_events_processed_at", "processed_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[str] = mapped_column(String(60), unique=True)
    event_type: Mapped[str] = mapped_column(String(100))
    category: Mapped[str] = mapped_column(String(40))
    source: Mapped[str] = mapped_column(String(120))
    source_mode: Mapped[str] = mapped_column(String(30), default="SIMULATED", index=True)
    provider: Mapped[str | None] = mapped_column(String(120), nullable=True)
    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    location_name: Mapped[str] = mapped_column(String(160))
    severity: Mapped[str] = mapped_column(String(20), index=True)
    schema_version: Mapped[int] = mapped_column(Integer, default=1)
    correlation_id: Mapped[str | None] = mapped_column(String(60), nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    status: Mapped[str] = mapped_column(String(30), default="RECEIVED", index=True)
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False)
    kafka_topic: Mapped[str | None] = mapped_column(String(120), nullable=True)
    kafka_partition: Mapped[int | None] = mapped_column(Integer, nullable=True)
    kafka_offset: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sequence_number: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    event_metadata: Mapped[dict[str, Any]] = mapped_column("metadata", JSONB, default=dict)
    is_late: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    lateness_seconds: Mapped[float] = mapped_column(Float, default=0)
    data_freshness_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    processing_duration_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    correlation_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    correlation_reasons: Mapped[list[str]] = mapped_column(JSONB, default=list)

    incident_links: Mapped[list["IncidentEvent"]] = relationship(back_populates="event", cascade="all, delete-orphan")
    deliveries: Mapped[list["Delivery"]] = relationship(back_populates="event")

if TYPE_CHECKING:
    from app.models.delivery import Delivery
    from app.models.incident_event import IncidentEvent
