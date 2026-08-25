from datetime import datetime
from typing import Any, Literal

from app.schemas import ApiModel
from app.schemas.event import EventResponse


class KafkaMetadata(ApiModel):
    topic: str
    partition: int
    offset: int


class EventProcessedData(ApiModel):
    event: EventResponse
    kafka: KafkaMetadata


class MetricsUpdatedData(ApiModel):
    total_events: int
    events_last_minute: int
    connected_clients: int
    duplicate_events: int = 0
    average_processing_ms: float = 0


class WebSocketMessage(ApiModel):
    type: Literal[
        "EVENT_PROCESSED",
        "EVENT_CORRELATED",
        "INCIDENT_UPDATED",
        "ROUTING_UPDATED",
        "DELIVERY_STATUS_UPDATED",
        "SERVICE_STATUS_UPDATED",
        "DUPLICATE_DETECTED",
        "METRICS_UPDATED",
        "REPLAY_EVENT",
        "SYSTEM_HEALTH_CHANGED",
    ]
    timestamp: datetime
    data: dict[str, Any]
