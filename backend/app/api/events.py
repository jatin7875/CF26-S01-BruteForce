import asyncio
import logging
from datetime import datetime
from typing import Annotated

from aiokafka.errors import KafkaError
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.config import settings
from app.core.dependencies import DbSession, ProducerIdentity, get_current_user, require_producer
from app.kafka.producer import kafka_producer
from app.schemas.event import EventAccepted, EventCreate, EventEnvelope, EventPage, EventResponse
from app.services import event_service
from app.models.rejected_event import RejectedEvent
from app.models.user import User
from app.redis.client import redis_client
from app.utils.datetime import utc_now

logger = logging.getLogger("citypulse.gateway")
router = APIRouter(prefix="/events", tags=["Events"])


@router.post("", response_model=EventAccepted, status_code=status.HTTP_202_ACCEPTED, summary="Accept a city event into Kafka")
async def create_event(payload: EventCreate, request: Request, db: DbSession, producer: Annotated[ProducerIdentity, Depends(require_producer)]) -> EventAccepted:
    """Validate a v1/v2 event and publish it to Kafka; the consumer owns deduplication and persistence."""
    if producer.source != "*" and payload.source != producer.source:
        db.add(RejectedEvent(event_id=payload.event_id, producer_id=producer.producer_id, reason="producer source mismatch", rejected_at=utc_now(), request_id=getattr(request.state, "request_id", None), details={"declaredSource": payload.source}))
        await db.commit()
        await redis_client.increment_metric("rejected")
        raise HTTPException(status_code=403, detail="Producer is not authorized for this event source")
    if payload.category not in producer.allowed_categories:
        db.add(RejectedEvent(event_id=payload.event_id, producer_id=producer.producer_id, reason="producer category not allowed", rejected_at=utc_now(), request_id=getattr(request.state, "request_id", None), details={"category": payload.category}))
        await db.commit()
        await redis_client.increment_metric("rejected")
        raise HTTPException(status_code=403, detail="Producer is not authorized for this event category")
    event_metadata = {**payload.event_metadata, "producerId": producer.producer_id, "producerServiceId": producer.service_id}
    envelope = EventEnvelope(**payload.model_dump(exclude={"event_metadata"}), metadata=event_metadata, receivedAt=utc_now())
    try:
        metadata = await asyncio.wait_for(
            kafka_producer.publish_event(envelope),
            timeout=settings.kafka_publish_timeout_seconds,
        )
    except (TimeoutError, KafkaError, OSError) as exc:
        kafka_producer.connected = False
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Event fabric temporarily unavailable") from exc
    logger.info("[EVENT_GATEWAY] accepted eventId=%s", payload.event_id)
    await redis_client.increment_metric("accepted")
    return EventAccepted(
        eventId=payload.event_id,
        topic=metadata.topic,
        receivedAt=envelope.received_at,
    )


@router.get("", response_model=EventPage, summary="List normalized city events")
async def list_events(
    db: DbSession, page: Annotated[int, Query(ge=1)] = 1, page_size: Annotated[int, Query(alias="pageSize", ge=1, le=200)] = 50,
    search: str | None = None, category: str | None = None, severity: str | None = None,
    source: str | None = None, event_status: Annotated[str | None, Query(alias="status")] = None,
    incident_id: Annotated[str | None, Query(alias="incidentId")] = None,
    start_time: Annotated[datetime | None, Query(alias="startTime")] = None,
    end_time: Annotated[datetime | None, Query(alias="endTime")] = None,
    _: Annotated[User, Depends(get_current_user)] = None,
) -> EventPage:
    return await event_service.list_events(db, page=page, page_size=page_size, search=search, category=category, severity=severity, source=source, event_status=event_status, incident_id=incident_id, start_time=start_time, end_time=end_time)


@router.get("/{event_id}", response_model=EventResponse, summary="Get one processed event")
async def get_event(event_id: str, db: DbSession, _: Annotated[User, Depends(get_current_user)]) -> EventResponse:
    return await event_service.get_event(db, event_id)
