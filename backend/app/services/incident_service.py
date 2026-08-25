from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import not_found
from app.models.delivery import Delivery
from app.models.incident import Incident
from app.models.incident_event import IncidentEvent
from app.schemas.delivery import DeliveryResponse
from app.schemas.event import Location
from app.schemas.incident import IncidentDetail, IncidentPage, IncidentResponse, SeverityContributor
from app.services.event_service import serialize_event

def serialize_incident(incident: Incident) -> IncidentResponse:
    services = list(dict.fromkeys(d.target_service.name.replace(" Service", "") for d in incident.deliveries))
    return IncidentResponse(
        incidentId=incident.incident_id, title=incident.title, description=incident.description,
        severityScore=incident.severity_score, severityLevel=incident.severity_level, status=incident.status,
        location=Location(lat=incident.latitude, lng=incident.longitude, name=incident.location_name),
        eventCount=len(incident.event_links), serviceCount=len(services), targetServices=services,
        firstEventTime=incident.first_event_time, lastEventTime=incident.last_event_time,
        incidentType=incident.incident_type,
    )


def incident_options():
    return (
        selectinload(Incident.event_links).selectinload(IncidentEvent.event),
        selectinload(Incident.deliveries).selectinload(Delivery.target_service),
    )


async def list_incidents(db: AsyncSession, *, page: int, page_size: int, status: str | None = None, severity: str | None = None, location: str | None = None, search: str | None = None) -> IncidentPage:
    filters = []
    if status: filters.append(Incident.status == status)
    if severity: filters.append(Incident.severity_level == severity)
    if location: filters.append(Incident.location_name.ilike(f"%{location}%"))
    if search:
        term = f"%{search}%"
        filters.append(or_(Incident.incident_id.ilike(term), Incident.title.ilike(term), Incident.location_name.ilike(term)))
    total = await db.scalar(select(func.count(Incident.id)).where(*filters)) or 0
    result = await db.scalars(select(Incident).options(*incident_options()).where(*filters).order_by(Incident.last_event_time.desc()).offset((page - 1) * page_size).limit(page_size))
    return IncidentPage(items=[serialize_incident(item) for item in result], page=page, pageSize=page_size, total=total)


async def get_incident_model(db: AsyncSession, incident_id: str) -> Incident:
    incident = await db.scalar(select(Incident).options(*incident_options()).where(Incident.incident_id == incident_id))
    if incident is None:
        raise not_found("Incident", incident_id)
    return incident


async def get_incident(db: AsyncSession, incident_id: str) -> IncidentDetail:
    incident = await get_incident_model(db, incident_id)
    summary = serialize_incident(incident)
    events = sorted((link.event for link in incident.event_links), key=lambda item: item.event_time)
    deliveries = [DeliveryResponse(deliveryId=d.delivery_id, service=d.target_service.name.replace(" Service", ""), status=d.status, attemptTime=d.attempt_time, deliveredAt=d.delivered_at, attemptCount=d.attempt_count, errorMessage=d.error_message, recoveredAt=d.recovered_at) for d in incident.deliveries]
    contributors = [SeverityContributor(name=item.get("signal", "UNKNOWN").replace("_", " ").title(), score=int(item.get("points", 0))) for item in (incident.severity_contributors or [])]
    return IncidentDetail(**summary.model_dump(), events=[serialize_event(e) for e in events], deliveries=deliveries, severityContributors=contributors)


async def get_incident_deliveries(db: AsyncSession, incident_id: str) -> list[DeliveryResponse]:
    return (await get_incident(db, incident_id)).deliveries


async def get_incident_timeline(db: AsyncSession, incident_id: str) -> list[dict]:
    incident = await get_incident_model(db, incident_id)
    return [{
        "eventId": link.event.event_id,
        "eventType": link.event.event_type,
        "eventTime": link.event.event_time,
        "source": link.event.source,
        "correlationScore": link.correlation_score,
        "correlationReasons": link.correlation_reasons or [],
        "isLate": link.event.is_late,
    } for link in sorted(incident.event_links, key=lambda item: item.event.event_time)]


async def get_incident_severity(db: AsyncSession, incident_id: str) -> dict:
    incident = await get_incident_model(db, incident_id)
    return {
        "incidentId": incident.incident_id,
        "score": incident.severity_score,
        "level": incident.severity_level,
        "contributors": incident.severity_contributors or [],
    }
