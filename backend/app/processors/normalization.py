from app.config import settings
from app.schemas.event import EventEnvelope
from app.schemas.normalized_event import NormalizedEvent


def normalize_event(event: EventEnvelope) -> NormalizedEvent:
    lateness = max(0.0, (event.received_at - event.event_time).total_seconds())
    data = event.model_dump()
    data.update(
        event_type=event.event_type.strip().upper().replace(" ", "_"),
        source=event.source.strip(),
        payload=dict(event.payload),
        event_metadata=dict(event.event_metadata),
        is_late=lateness > settings.late_event_threshold_seconds,
        lateness_seconds=round(lateness, 3),
    )
    return NormalizedEvent.model_validate(data)
