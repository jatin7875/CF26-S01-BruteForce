from datetime import datetime
from typing import Literal

from app.schemas import ApiModel

ServiceStatus = Literal["ONLINE", "OFFLINE", "DEGRADED", "RECOVERING"]


class ServiceResponse(ApiModel):
    service_id: str
    name: str
    category: str
    status: str
    subscribed_categories: list[str]
    consumer_lag: int | None
    delivered: int
    pending: int
    failed: int
    last_seen: datetime


class ServiceStatusUpdate(ApiModel):
    status: ServiceStatus


class ServiceDetail(ServiceResponse):
    recent_deliveries: list[dict]
