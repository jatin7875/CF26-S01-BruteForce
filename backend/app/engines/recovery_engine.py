from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.delivery import Delivery
from app.models.service import Service
from app.utils.datetime import utc_now


async def recover_pending_deliveries(db: AsyncSession, service: Service) -> list[Delivery]:
    deliveries = list(await db.scalars(select(Delivery).where(
        Delivery.target_service_id == service.id,
        Delivery.status == "PENDING",
        Delivery.attempt_count < settings.max_delivery_retries,
    ).with_for_update()))
    now = utc_now()
    for delivery in deliveries:
        delivery.status = "DELIVERED"
        delivery.attempt_count += 1
        delivery.attempt_time = now
        delivery.delivered_at = now
        delivery.recovered_at = now
        delivery.error_message = None
        service.pending_count = max(0, service.pending_count - 1)
        service.delivered_count += 1
    return deliveries
