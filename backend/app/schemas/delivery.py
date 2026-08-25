from datetime import datetime

from app.schemas import ApiModel


class DeliveryResponse(ApiModel):
    delivery_id: str
    service: str
    status: str
    attempt_time: datetime
    delivered_at: datetime | None
    attempt_count: int
    error_message: str | None
    recovered_at: datetime | None = None
