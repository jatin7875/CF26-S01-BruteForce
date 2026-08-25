from app.schemas import ApiModel


class ActivityPoint(ApiModel):
    timestamp: str
    events: int


class MetricsResponse(ApiModel):
    event_activity: list[ActivityPoint]
    event_categories: dict[str, int]
    ingestion: dict
    processing: dict
    kafka: dict
    incidents: dict
    delivery: dict
    websocket: dict
