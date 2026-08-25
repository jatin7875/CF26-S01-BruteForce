from app.schemas import ApiModel
from app.schemas.incident import IncidentResponse


class DashboardSummary(ApiModel):
    events_per_second: float
    events_per_minute: int
    total_events: int
    active_incidents: int
    critical_incidents: int
    duplicate_events: int
    online_services: int
    total_services: int
    consumer_lag: int
    connected_websocket_clients: int
    recent_incidents: list[IncidentResponse]
