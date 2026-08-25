from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class IncidentEvent(Base):
    __tablename__ = "incident_events"
    __table_args__ = (UniqueConstraint("incident_id", "event_id", name="uq_incident_event_link"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id", ondelete="CASCADE"), index=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), index=True)
    linked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    correlation_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    correlation_reasons: Mapped[list[str]] = mapped_column(JSONB, default=list)

    incident: Mapped["Incident"] = relationship(back_populates="event_links")
    event: Mapped["Event"] = relationship(back_populates="incident_links")

if TYPE_CHECKING:
    from app.models.event import Event
    from app.models.incident import Incident
