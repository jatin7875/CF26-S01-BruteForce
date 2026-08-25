from app.models.incident import Incident
from app.rules.routing_rules import ROUTING_RULES


def select_targets(incident: Incident) -> tuple[str, ...]:
    if incident.incident_type == "FLOOD" and incident.severity_level == "LOW":
        return ()
    if incident.incident_type == "CITY_EVENT":
        return ()
    return ROUTING_RULES.get(incident.incident_type or "", ())
