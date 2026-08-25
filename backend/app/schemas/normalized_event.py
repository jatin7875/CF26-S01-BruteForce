from datetime import datetime
from typing import Any

from pydantic import Field

from app.schemas import ApiModel
from app.schemas.event import Location


class NormalizedEvent(ApiModel):
    event_id: str
    event_type: str
    category: str
    source: str
    source_mode: str
    provider: str | None
    event_time: datetime
    received_at: datetime
    location: Location
    severity: str
    schema_version: int
    correlation_id: str | None = None
    payload: dict[str, Any]
    sequence_number: int | None = None
    event_metadata: dict[str, Any] = Field(default_factory=dict)
    is_late: bool
    lateness_seconds: float
    data_freshness_seconds: float | None = None
