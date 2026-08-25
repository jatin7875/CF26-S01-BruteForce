from datetime import datetime
from typing import Any

from pydantic import Field

from app.schemas import ApiModel


class AuditLogResponse(ApiModel):
    id: int
    actor_username: str
    actor_role: str
    action: str
    resource_type: str
    resource_id: str | None
    timestamp: datetime
    ip_address: str | None
    request_id: str | None
    details: dict[str, Any]


class ProducerCreate(ApiModel):
    producer_id: str = Field(min_length=3, max_length=80, pattern=r"^[a-zA-Z0-9_.-]+$")
    name: str = Field(min_length=3, max_length=140)
    source: str = Field(min_length=1, max_length=120)
    service_id: str | None = Field(None, max_length=60)
    allowed_categories: list[str] = Field(min_length=1)
    rate_limit_per_minute: int = Field(1200, ge=1, le=1_000_000)


class ProducerResponse(ApiModel):
    producer_id: str
    name: str
    source: str
    service_id: str | None
    allowed_categories: list[str]
    rate_limit_per_minute: int
    is_active: bool
    created_at: datetime


class ProducerCreated(ProducerResponse):
    api_key: str
