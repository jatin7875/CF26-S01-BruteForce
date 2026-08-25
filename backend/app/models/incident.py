from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class Incident(TimestampMixin, Base):
    __tablename__ = "incidents"
    __table_args__ = (Index("ix_incidents_status", "status"), Index("ix_incidents_severity_level", "severity_level"))

    id: Mapped[int] = mapped_column(primary_key=True)
    incident_id: Mapped[str] = mapped_column(String(60), unique=True)
    title: Mapped[str] = mapped_column(String(180))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    severity_score: Mapped[int] = mapped_column(Integer)
    severity_level: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(30))
    confidence_status: Mapped[str] = mapped_column(String(20), default="POTENTIAL")
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    location_name: Mapped[str] = mapped_column(String(160))
    first_event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    incident_type: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    severity_contributors: Mapped[list[dict]] = mapped_column(JSONB, default=list)

    event_links: Mapped[list["IncidentEvent"]] = relationship(back_populates="incident", cascade="all, delete-orphan")
    deliveries: Mapped[list["Delivery"]] = relationship(back_populates="incident", cascade="all, delete-orphan")

if TYPE_CHECKING:
    from app.models.delivery import Delivery
    from app.models.incident_event import IncidentEvent
