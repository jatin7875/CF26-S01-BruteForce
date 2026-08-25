from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, Float, Index, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class EventProvenance(Base):
    __tablename__ = "event_provenance"
    __table_args__ = (
        Index("ix_event_provenance_event_timestamp", "event_id", "timestamp"),
        Index("ix_event_provenance_incident_id", "incident_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[str] = mapped_column(String(60), index=True)
    incident_id: Mapped[str | None] = mapped_column(String(60), nullable=True)
    stage: Mapped[str] = mapped_column(String(80))
    component: Mapped[str] = mapped_column(String(120))
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(30), default="SUCCESS")
    duration_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    details: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    kafka_topic: Mapped[str | None] = mapped_column(String(120), nullable=True)
    kafka_partition: Mapped[int | None] = mapped_column(Integer, nullable=True)
    kafka_offset: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
