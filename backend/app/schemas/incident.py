from datetime import datetime

from app.schemas import ApiModel
from app.schemas.delivery import DeliveryResponse
from app.schemas.event import EventResponse, Location


class SeverityContributor(ApiModel):
    name: str
    score: int


class IncidentResponse(ApiModel):
    incident_id: str
    title: str
    description: str | None = None
    severity_score: int
    severity_level: str
    status: str
    confidence_status: str = "POTENTIAL"
    location: Location
    event_count: int
    service_count: int
    target_services: list[str]
    first_event_time: datetime
    last_event_time: datetime
    incident_type: str | None = None


class IncidentDetail(IncidentResponse):
    events: list[EventResponse]
    deliveries: list[DeliveryResponse]
    severity_contributors: list[SeverityContributor]


class IncidentPage(ApiModel):
    items: list[IncidentResponse]
    page: int
    page_size: int
    total: int
