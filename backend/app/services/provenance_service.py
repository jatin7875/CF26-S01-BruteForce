from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event_provenance import EventProvenance
from app.utils.datetime import utc_now


def record_step(
    db: AsyncSession,
    *,
    event_id: str,
    stage: str,
    component: str,
    incident_id: str | None = None,
    timestamp: datetime | None = None,
    status: str = "SUCCESS",
    duration_ms: float | None = None,
    details: dict[str, Any] | None = None,
    kafka_topic: str | None = None,
    kafka_partition: int | None = None,
    kafka_offset: int | None = None,
) -> EventProvenance:
    step = EventProvenance(
        event_id=event_id,
        incident_id=incident_id,
        stage=stage,
        component=component,
        timestamp=timestamp or utc_now(),
        status=status,
        duration_ms=duration_ms,
        details=details or {},
        kafka_topic=kafka_topic,
        kafka_partition=kafka_partition,
        kafka_offset=kafka_offset,
    )
    db.add(step)
    return step


async def get_steps(db: AsyncSession, event_id: str) -> list[EventProvenance]:
    return list(await db.scalars(select(EventProvenance).where(EventProvenance.event_id == event_id).order_by(EventProvenance.timestamp, EventProvenance.id)))
