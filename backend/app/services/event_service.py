from datetime import datetime

from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event
from app.schemas.event import EventEnvelope, EventPage, EventResponse, Location
from app.utils.datetime import utc_now


def serialize_event(event: Event) -> EventResponse:
    return EventResponse(
        eventId=event.event_id,
        eventType=event.event_type,
        category=event.category,
        source=event.source,
        sourceMode=event.source_mode or "SIMULATED",
        provider=event.provider or event.source or "CityPulse",
        eventTime=event.event_time,
        receivedAt=event.received_at,
        location=Location(lat=event.latitude, lng=event.longitude, name=event.location_name),
        severity=event.severity,
        schemaVersion=event.schema_version,
        correlationId=event.correlation_id,
        status=event.status,
        payload=event.payload,
        kafkaTopic=event.kafka_topic,
        kafkaPartition=event.kafka_partition,
        kafkaOffset=event.kafka_offset,
        processedAt=event.processed_at,
        sequenceNumber=event.sequence_number,
        metadata=event.event_metadata or {},
        isLate=event.is_late,
        latenessSeconds=event.lateness_seconds,
        processingDurationMs=event.processing_duration_ms,
        correlationScore=event.correlation_score,
        correlationReasons=event.correlation_reasons or [],
    )


async def event_exists(db: AsyncSession, event_id: str) -> bool:
    return await db.scalar(select(Event.id).where(Event.event_id == event_id)) is not None


async def persist_processed_event(
    db: AsyncSession,
    data: EventEnvelope,
    *,
    kafka_topic: str,
    kafka_partition: int,
    kafka_offset: int,
) -> tuple[EventResponse, bool]:
    existing = await db.scalar(select(Event).where(Event.event_id == data.event_id))
    if existing is not None:
        return serialize_event(existing), False
    event = Event(
        event_id=data.event_id,
        event_type=data.event_type,
        category=data.category,
        source=data.source,
        source_mode=data.source_mode,
        provider=data.provider,
        event_time=data.event_time,
        received_at=data.received_at,
        latitude=data.location.lat,
        longitude=data.location.lng,
        location_name=data.location.name,
        severity=data.severity,
        schema_version=data.schema_version,
        correlation_id=data.correlation_id,
        payload=data.payload,
        status="PROCESSED",
        kafka_topic=kafka_topic,
        kafka_partition=kafka_partition,
        kafka_offset=kafka_offset,
        processed_at=utc_now(),
        is_duplicate=False,
    )
    db.add(event)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        existing = await db.scalar(select(Event).where(Event.event_id == data.event_id))
        if existing is None:
            raise
        return serialize_event(existing), False
    await db.refresh(event)
    return serialize_event(event), True


async def list_events(
    db: AsyncSession, *, page: int, page_size: int, search: str | None = None,
    category: str | None = None, severity: str | None = None, source: str | None = None,
    event_status: str | None = None, incident_id: str | None = None,
    start_time: datetime | None = None, end_time: datetime | None = None,
) -> EventPage:
    filters = []
    if search:
        term = f"%{search}%"
        filters.append(or_(Event.event_id.ilike(term), Event.event_type.ilike(term), Event.source.ilike(term), Event.location_name.ilike(term), Event.correlation_id.ilike(term)))
    if category: filters.append(Event.category == category)
    if severity: filters.append(Event.severity == severity)
    if source: filters.append(Event.source == source)
    if event_status: filters.append(Event.status == event_status)
    if incident_id: filters.append(Event.correlation_id == incident_id)
    if start_time: filters.append(Event.event_time >= start_time)
    if end_time: filters.append(Event.event_time <= end_time)
    total = await db.scalar(select(func.count(Event.id)).where(*filters)) or 0
    result = await db.scalars(select(Event).where(*filters).order_by(Event.event_time.desc()).offset((page - 1) * page_size).limit(page_size))
    return EventPage(items=[serialize_event(item) for item in result], page=page, pageSize=page_size, total=total)


async def get_event(db: AsyncSession, event_id: str) -> EventResponse:
    event = await db.scalar(select(Event).where(Event.event_id == event_id))
    if event is None:
        raise HTTPException(status_code=404, detail=f"Event {event_id} was not found")
    return serialize_event(event)
