from datetime import datetime
from typing import Any, Literal

from pydantic import Field, field_validator

from app.schemas import ApiModel

Severity = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
Category = Literal["TRAFFIC", "EMERGENCY", "WEATHER", "CITIZEN", "UTILITY", "TRANSPORT"]
EventStatus = Literal["ACCEPTED", "PROCESSING", "RECEIVED", "VALIDATED", "PROCESSED", "REJECTED", "DUPLICATE"]


class Location(ApiModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    name: str = Field(min_length=1, max_length=160)


class EventCreate(ApiModel):
    event_id: str = Field(min_length=3, max_length=60)
    event_type: str = Field(min_length=2, max_length=100)
    category: Category
    source: str = Field(min_length=2, max_length=120)
    source_mode: Literal["REAL_API", "USER_REPORTED", "SIMULATED"] = Field("SIMULATED")
    provider: str | None = Field(None, max_length=120)
    event_time: datetime
    location: Location
    severity: Severity
    schema_version: int = Field(1, ge=1)
    correlation_id: str | None = Field(None, max_length=60)
    payload: dict[str, Any] = Field(default_factory=dict)
    sequence_number: int | None = Field(None, ge=0)
    event_metadata: dict[str, Any] = Field(default_factory=dict, alias="metadata")

    @field_validator("event_time")
    @classmethod
    def timezone_required(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("eventTime must include a timezone")
        return value

    @field_validator("schema_version")
    @classmethod
    def supported_schema_version(cls, value: int) -> int:
        if value not in (1, 2):
            raise ValueError(f"Unsupported schema version: {value}")
        return value


class EventEnvelope(EventCreate):
    received_at: datetime


class EventAccepted(ApiModel):
    event_id: str
    status: Literal["ACCEPTED"] = "ACCEPTED"
    topic: str
    received_at: datetime
    message: str = "Event accepted by CityPulse event fabric"


class EventResponse(ApiModel):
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
    correlation_id: str | None
    status: str
    payload: dict[str, Any]
    kafka_topic: str | None = None
    kafka_partition: int | None = None
    kafka_offset: int | None = None
    processed_at: datetime | None = None
    sequence_number: int | None = None
    event_metadata: dict[str, Any] = Field(default_factory=dict, alias="metadata")
    is_late: bool = False
    lateness_seconds: float = 0
    data_freshness_seconds: float | None = None
    processing_duration_ms: float | None = None
    correlation_score: int | None = None
    correlation_reasons: list[str] = Field(default_factory=list)


class EventPage(ApiModel):
    items: list[EventResponse]
    page: int
    page_size: int
    total: int
