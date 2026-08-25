from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.engines.correlation_engine import classify_incident, title_for
from app.models.event import Event
from app.models.incident import Incident
from app.models.incident_event import IncidentEvent
from app.rules.severity_rules import SEVERITY_WEIGHTS, severity_level


def calculate_severity(events: list[Event]) -> tuple[int, str, list[dict]]:
    event_types = {event.event_type for event in events}
    contributors: list[dict] = []
    if any("ACCIDENT" in value for value in event_types):
        contributors.append({"signal": "ROAD_ACCIDENT", "points": SEVERITY_WEIGHTS["ROAD_ACCIDENT"]})
    if any("CONGESTION" in value for value in event_types):
        contributors.append({"signal": "CONGESTION_HIGH", "points": SEVERITY_WEIGHTS["CONGESTION_HIGH"]})
    if any(any(token in value for token in ("HEAVY_RAIN", "STORM", "FLOOD", "WATERLOGGING")) for value in event_types):
        contributors.append({"signal": "HAZARDOUS_WEATHER", "points": SEVERITY_WEIGHTS["HAZARDOUS_WEATHER"]})
    if any("AMBULANCE" in value or value == "EMERGENCY_REQUEST" for value in event_types):
        contributors.append({"signal": "AMBULANCE_REQUEST", "points": SEVERITY_WEIGHTS["AMBULANCE_REQUEST"]})
    citizen_events = [event for event in events if event.category == "CITIZEN"]
    citizen_strength = len({event.source for event in citizen_events}) + sum(max(0, int(event.payload.get("reports", 0)) - 1) for event in citizen_events)
    if citizen_strength >= 3:
        contributors.append({"signal": "MULTIPLE_CITIZEN_REPORTS", "points": SEVERITY_WEIGHTS["MULTIPLE_CITIZEN_REPORTS"]})
    if any(any(token in value for token in ("POWER_OUTAGE", "WATER_PIPE_FAILURE", "WATER_SUPPLY_INTERRUPTED")) for value in event_types):
        contributors.append({"signal": "CRITICAL_INFRASTRUCTURE_FAILURE", "points": SEVERITY_WEIGHTS["CRITICAL_INFRASTRUCTURE_FAILURE"]})
    if any("FIRE" in value for value in event_types):
        contributors.append({"signal": "FIRE", "points": SEVERITY_WEIGHTS["FIRE"]})
    score = min(100, sum(item["points"] for item in contributors))
    level = severity_level(score)
    return score, level, contributors


async def recalculate(db: AsyncSession, incident: Incident) -> tuple[int, str, list[dict]]:
    events = list(await db.scalars(select(Event).join(IncidentEvent, IncidentEvent.event_id == Event.id).where(IncidentEvent.incident_id == incident.id)))
    score, level, contributors = calculate_severity(events)
    incident.severity_score = score
    incident.severity_level = level
    incident.severity_contributors = contributors
    incident_type = classify_incident({event.event_type for event in events})
    incident.incident_type = incident_type
    incident.title = title_for(incident_type)
    incident.first_event_time = min(event.event_time for event in events)
    incident.last_event_time = max(event.event_time for event in events)
    return score, level, contributors
