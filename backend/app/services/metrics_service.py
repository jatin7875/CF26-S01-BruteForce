from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event
from app.models.duplicate_observation import DuplicateObservation
from app.models.delivery import Delivery
from app.models.incident import Incident
from app.models.rejected_event import RejectedEvent
from app.kafka.observability import active_consumer_count
from app.schemas.metrics import ActivityPoint, MetricsResponse
from app.utils.datetime import utc_now


async def get_realtime_metrics(db: AsyncSession, connected_clients: int = 0) -> dict:
    cutoff = utc_now() - timedelta(minutes=1)
    total_events = await db.scalar(select(func.count(Event.id))) or 0
    recent = await db.scalar(select(func.count(Event.id)).where(Event.processed_at >= cutoff)) or 0
    duplicates = await db.scalar(select(func.count(DuplicateObservation.id))) or 0
    average = await db.scalar(select(func.avg(Event.processing_duration_ms)).where(Event.processing_duration_ms.is_not(None))) or 0
    return {
        "totalEvents": total_events,
        "eventsLastMinute": recent,
        "connectedClients": connected_clients,
        "duplicateEvents": duplicates,
        "averageProcessingMs": round(float(average), 2),
    }


async def get_metrics(db: AsyncSession) -> MetricsResponse:
    from app.kafka.consumer import kafka_consumer

    buckets = await db.execute(select(func.date_trunc("minute", Event.event_time).label("minute"), func.count(Event.id)).group_by("minute").order_by("minute"))
    categories = await db.execute(select(Event.category, func.count(Event.id)).group_by(Event.category))
    cutoff = utc_now() - timedelta(minutes=1)
    processed_last_minute = await db.scalar(select(func.count(Event.id)).where(Event.processed_at >= cutoff)) or 0
    total_events = await db.scalar(select(func.count(Event.id))) or 0
    duplicates = await db.scalar(select(func.count(DuplicateObservation.id))) or 0
    rejected = await db.scalar(select(func.count(RejectedEvent.id))) or 0
    recent_duplicates = await db.scalar(select(func.count(DuplicateObservation.id)).where(DuplicateObservation.observed_at >= cutoff)) or 0
    recent_rejected = await db.scalar(select(func.count(RejectedEvent.id)).where(RejectedEvent.rejected_at >= cutoff)) or 0
    average = await db.scalar(select(func.avg(Event.processing_duration_ms)).where(Event.processing_duration_ms.is_not(None))) or 0
    p95 = await db.scalar(select(func.percentile_cont(0.95).within_group(Event.processing_duration_ms)).where(Event.processing_duration_ms.is_not(None))) or 0
    late = await db.scalar(select(func.count(Event.id)).where(Event.is_late.is_(True))) or 0
    active_incidents = await db.scalar(select(func.count(Incident.id)).where(Incident.status == "ACTIVE")) or 0
    critical_incidents = await db.scalar(select(func.count(Incident.id)).where(Incident.severity_level == "CRITICAL", Incident.status != "RESOLVED")) or 0
    delivery_rows = await db.execute(select(Delivery.status, func.count(Delivery.id)).group_by(Delivery.status))
    delivery_counts = {name.lower(): count for name, count in delivery_rows}
    recovered = await db.scalar(select(func.count(Delivery.id)).where(Delivery.recovered_at.is_not(None))) or 0
    lag = await kafka_consumer.lag_snapshot()
    consumers = await active_consumer_count()
    recent_incoming = processed_last_minute + recent_duplicates + recent_rejected
    return MetricsResponse(
        eventActivity=[ActivityPoint(timestamp=minute.strftime("%H:%M"), events=count) for minute, count in buckets],
        eventCategories={name.lower(): count for name, count in categories},
        ingestion={
            "incomingPerSecond": round(recent_incoming / 60, 2),
            "acceptedTotal": total_events + duplicates,
            "rejectedTotal": rejected,
        },
        processing={
            "processedPerSecond": round(processed_last_minute / 60, 2),
            "processedTotal": total_events,
            "duplicatesTotal": duplicates,
            "lateEventsTotal": late,
            "averageLatencyMs": round(float(average), 2),
            "p95LatencyMs": round(float(p95), 2),
        },
        kafka={"consumerLag": lag["total"], "activeConsumers": consumers, "partitions": lag["partitions"], "available": lag["available"]},
        incidents={"active": active_incidents, "critical": critical_incidents},
        delivery={"pending": delivery_counts.get("pending", 0), "failed": delivery_counts.get("failed", 0), "delivered": delivery_counts.get("delivered", 0), "recovered": recovered},
        websocket={"connectedClients": 0},
    )
