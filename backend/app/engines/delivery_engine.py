import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.delivery import Delivery
from app.models.event import Event
from app.models.incident import Incident
from app.models.service import Service
from app.utils.datetime import utc_now
from app.utils.identifiers import delivery_identifier

logger = logging.getLogger("citypulse.delivery")


async def create_missing_deliveries(db: AsyncSession, incident: Incident, event: Event, service_ids: tuple[str, ...]) -> list[Delivery]:
    if not service_ids:
        return []
    services = {item.service_id: item for item in await db.scalars(select(Service).where(Service.service_id.in_(service_ids)))}
    existing = set(await db.scalars(select(Service.service_id).join(Delivery, Delivery.target_service_id == Service.id).where(Delivery.incident_id == incident.id)))
    created: list[Delivery] = []
    now = utc_now()
    for service_id in service_ids:
        service = services.get(service_id)
        if service is None or service_id in existing:
            continue
        delivered = service.status in ("ONLINE", "DEGRADED")
        delivery = Delivery(
            delivery_id=delivery_identifier(),
            event_id=event.id,
            incident_id=incident.id,
            target_service=service,
            status="DELIVERED" if delivered else "PENDING",
            attempt_time=now,
            delivered_at=now if delivered else None,
            attempt_count=1,
            error_message=None if delivered else f"{service.name} is {service.status}",
        )
        db.add(delivery)
        if delivered:
            service.delivered_count += 1
        else:
            service.pending_count += 1
        created.append(delivery)
        logger.info("[DELIVERY] incident=%s service=%s status=%s", incident.incident_id, service.name, delivery.status)
    await db.flush()
    return created
