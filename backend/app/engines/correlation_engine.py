from dataclasses import dataclass

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import settings
from app.models.incident import Incident
from app.models.incident_event import IncidentEvent
from app.rules.category_rules import categories_compatible
from app.rules.correlation_rules import COMPATIBLE_CATEGORY_POINTS, CORRELATION_ID_POINTS, DISTANCE_POINTS, SAME_SOURCE_POINTS, TIME_POINTS
from app.schemas.normalized_event import NormalizedEvent
from app.utils.geo import haversine_km
from app.utils.identifiers import incident_identifier
from app.utils.datetime import utc_now


@dataclass(frozen=True)
class CorrelationResult:
    incident: Incident
    created: bool
    score: int
    reasons: list[str]
    distance_km: float | None
    time_difference_seconds: float | None


def classify_incident(event_types: set[str]) -> str:
    ordered = (
        ("ROAD_ACCIDENT", lambda value: "ACCIDENT" in value),
        ("FIRE", lambda value: "FIRE" in value),
        ("WATER_PIPE_FAILURE", lambda value: any(token in value for token in ("PIPE", "WATER_SUPPLY", "PRESSURE_DROP"))),
        ("POWER_OUTAGE", lambda value: any(token in value for token in ("POWER", "VOLTAGE", "FEEDER"))),
        ("BUS_DELAY", lambda value: any(token in value for token in ("BUS", "ROUTE", "PASSENGER", "VEHICLE_BREAKDOWN"))),
        ("FLOOD", lambda value: any(token in value for token in ("FLOOD", "WATERLOGGING", "HEAVY_RAIN", "STORM", "DRAIN_LEVEL"))),
        ("TRAFFIC", lambda value: any(token in value for token in ("CONGESTION", "TRAFFIC", "QUEUE", "SIGNAL", "ROAD_BLOCKED"))),
    )
    for incident_type, matcher in ordered:
        if any(matcher(value) for value in event_types):
            return incident_type
    return "CITY_EVENT"


def title_for(incident_type: str) -> str:
    return {
        "ROAD_ACCIDENT": "Major Road Accident",
        "FIRE": "Fire Emergency",
        "FLOOD": "Urban Flooding",
        "POWER_OUTAGE": "Power Outage",
        "BUS_DELAY": "Public Transport Disruption",
        "WATER_PIPE_FAILURE": "Water Pipeline Failure",
        "TRAFFIC": "Traffic Disruption",
        "CITY_EVENT": "City Operations Event",
    }[incident_type]


def _points(value: float, bands: tuple[tuple[float, int], ...]) -> int:
    for upper, points in bands:
        if value <= upper:
            return points
    return 0


async def correlate(db: AsyncSession, event: NormalizedEvent) -> CorrelationResult:
    bucket = f"{event.location.lat:.2f}:{event.location.lng:.2f}:{int(event.event_time.timestamp()) // 600}"
    await db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:bucket))"), {"bucket": bucket})
    query = select(Incident).options(selectinload(Incident.event_links).selectinload(IncidentEvent.event)).where(Incident.status.in_(("ACTIVE", "MONITORING")))
    incidents = list(await db.scalars(query))

    if event.correlation_id:
        direct = next((item for item in incidents if item.incident_id == event.correlation_id), None)
        if direct is not None:
            return CorrelationResult(direct, False, 100, ["validated correlationId match", f"existing {direct.status.lower()} incident"], 0, 0)

    best: tuple[int, Incident, list[str], float, float] | None = None
    for incident in incidents:
        linked_events = [link.event for link in incident.event_links]
        categories = {linked.category for linked in linked_events}
        if not categories_compatible(event.category, categories):
            continue
        distance = haversine_km(event.location.lat, event.location.lng, incident.latitude, incident.longitude)
        if distance > settings.correlation_radius_km:
            continue
        differences = [abs((event.event_time - linked.event_time).total_seconds()) for linked in linked_events]
        time_difference = min(differences, default=abs((event.event_time - incident.last_event_time).total_seconds()))
        if time_difference > settings.correlation_window_minutes * 60:
            continue
        score = _points(distance, DISTANCE_POINTS) + _points(time_difference, TIME_POINTS) + COMPATIBLE_CATEGORY_POINTS
        reasons = [f"distance={distance:.3f}km", f"event-time difference={time_difference:.1f}s", f"compatible category {event.category}", f"existing {incident.status.lower()} incident"]
        if any(linked.source == event.source for linked in linked_events):
            score += SAME_SOURCE_POINTS
            reasons.append("same source context")
        if score >= settings.correlation_score_threshold and (best is None or score > best[0]):
            best = (score, incident, reasons, distance, time_difference)
    if best is not None:
        score, incident, reasons, distance, difference = best
        return CorrelationResult(incident, False, score, reasons, distance, difference)

    now = utc_now()
    incident_type = classify_incident({event.event_type})
    incident = Incident(
        incident_id=f"PENDING-{event.event_id}",
        title=title_for(incident_type),
        description=f"Intelligently created from {event.event_type} at {event.location.name}.",
        severity_score=0,
        severity_level="LOW",
        severity_contributors=[],
        incident_type=incident_type,
        status="ACTIVE",
        latitude=event.location.lat,
        longitude=event.location.lng,
        location_name=event.location.name,
        first_event_time=event.event_time,
        last_event_time=event.event_time,
    )
    db.add(incident)
    await db.flush()
    incident.incident_id = incident_identifier(now, incident.id)
    return CorrelationResult(incident, True, 0, ["no qualifying incident", "new incident created"], None, None)
