import logging
import uuid
from datetime import datetime

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel, Field

from app.kafka.producer import kafka_producer
from app.schemas.event import EventEnvelope, Location
from app.utils.datetime import utc_now
from app.config import settings

logger = logging.getLogger("citypulse.citizen")
router = APIRouter(prefix="/citizen-reports", tags=["Citizen"])


class CitizenReportCreate(BaseModel):
    reportType: str
    description: str
    severity: str
    latitude: float
    longitude: float
    locationName: str
    image: str | None = None


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def submit_citizen_report(payload: CitizenReportCreate, request: Request):
    event_id = f"EVT-CITIZEN-{uuid.uuid4().hex[:8].upper()}"
    event_time = utc_now()

    envelope = EventEnvelope(
        event_id=event_id,
        event_type=payload.reportType,
        category="CITIZEN",
        source="citypulse-citizen-report",
        source_mode="USER_REPORTED",
        provider="Citizen",
        event_time=event_time,
        received_at=utc_now(),
        location=Location(lat=payload.latitude, lng=payload.longitude, name=payload.locationName),
        severity=payload.severity.upper() if payload.severity else "MEDIUM",
        schema_version=2,
        correlation_id=None,
        payload={
            "description": payload.description,
            "hasImage": bool(payload.image)
        },
        metadata={"reporterType": "anonymous_citizen"}
    )

    try:
        await kafka_producer.publish_event(envelope)
    except Exception as exc:
        logger.exception("Failed to publish citizen report")
        raise HTTPException(status_code=503, detail="Service unavailable") from exc

    return {"status": "ACCEPTED", "eventId": event_id}
