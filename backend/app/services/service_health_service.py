from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import not_found
from app.models.service import Service
from app.models.delivery import Delivery
from app.engines.recovery_engine import recover_pending_deliveries
from app.schemas.delivery import DeliveryResponse
from app.schemas.service import ServiceDetail, ServiceResponse
from app.utils.datetime import utc_now


def serialize_service(item: Service, *, pending: int | None = None) -> ServiceResponse:
    return ServiceResponse(serviceId=item.service_id, name=item.name, category=item.category, status=item.status, subscribedCategories=item.subscribed_categories, consumerLag=item.consumer_lag, delivered=item.delivered_count, pending=item.pending_count if pending is None else pending, failed=item.failed_count, lastSeen=item.last_seen)


async def list_services(db: AsyncSession) -> list[ServiceResponse]:
    items = list(await db.scalars(select(Service).order_by(Service.name)))
    pending_rows = await db.execute(select(Delivery.target_service_id, func.count(Delivery.id)).where(Delivery.status == "PENDING").group_by(Delivery.target_service_id))
    pending_counts = {service_id: count for service_id, count in pending_rows.all()}
    return [serialize_service(item, pending=pending_counts.get(item.id, 0)) for item in items]


async def get_service_model(db: AsyncSession, service_id: str, include_deliveries: bool = False) -> Service:
    query = select(Service).where(Service.service_id == service_id)
    if include_deliveries:
        query = query.options(selectinload(Service.deliveries))
    service = await db.scalar(query)
    if service is None:
        raise not_found("Service", service_id)
    return service


async def get_service(db: AsyncSession, service_id: str) -> ServiceDetail:
    item = await get_service_model(db, service_id, True)
    recent = sorted(item.deliveries, key=lambda d: d.attempt_time, reverse=True)[:20]
    data = serialize_service(item, pending=sum(delivery.status == "PENDING" for delivery in item.deliveries)).model_dump()
    return ServiceDetail(**data, recentDeliveries=[{"deliveryId": d.delivery_id, "status": d.status, "attemptTime": d.attempt_time.isoformat()} for d in recent])


async def update_status(db: AsyncSession, service_id: str, new_status: str) -> ServiceResponse:
    response, _ = await update_status_with_recovery(db, service_id, new_status)
    return response


async def update_status_with_recovery(db: AsyncSession, service_id: str, new_status: str) -> tuple[ServiceResponse, list[Delivery]]:
    item = await get_service_model(db, service_id)
    previous_status = item.status
    item.status = new_status
    item.last_seen = utc_now()
    if new_status == "OFFLINE": item.consumer_lag = None
    elif new_status == "RECOVERING": item.consumer_lag = max(item.consumer_lag or 0, 1)
    else: item.consumer_lag = item.consumer_lag or 0
    recovered: list[Delivery] = []
    if new_status == "ONLINE" and previous_status != "ONLINE":
        recovered = await recover_pending_deliveries(db, item)
    await db.flush()
    item.pending_count = await db.scalar(select(func.count(Delivery.id)).where(Delivery.target_service_id == item.id, Delivery.status == "PENDING")) or 0
    await db.commit()
    await db.refresh(item)
    return serialize_service(item, pending=item.pending_count), recovered


async def pending_deliveries(db: AsyncSession, service_id: str) -> list[DeliveryResponse]:
    item = await get_service_model(db, service_id)
    rows = list(await db.scalars(select(Delivery).options(selectinload(Delivery.target_service)).where(Delivery.target_service_id == item.id, Delivery.status == "PENDING").order_by(Delivery.attempt_time)))
    return [DeliveryResponse(
        deliveryId=row.delivery_id,
        service=row.target_service.name.replace(" Service", ""),
        status=row.status,
        attemptTime=row.attempt_time,
        deliveredAt=row.delivered_at,
        attemptCount=row.attempt_count,
        errorMessage=row.error_message,
        recoveredAt=row.recovered_at,
    ) for row in rows]
