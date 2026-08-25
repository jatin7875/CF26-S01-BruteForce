from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event
from app.models.duplicate_observation import DuplicateObservation
from app.models.incident import Incident
from app.models.service import Service
from app.schemas.dashboard import DashboardSummary
from app.services.incident_service import incident_options, serialize_incident
from app.utils.datetime import utc_now
from app.websocket.manager import connection_manager
from app.kafka.consumer import kafka_consumer


async def get_summary(db: AsyncSession) -> DashboardSummary:
    total_events = await db.scalar(select(func.count(Event.id))) or 0
    events_per_minute = await db.scalar(select(func.count(Event.id)).where(Event.processed_at >= utc_now() - timedelta(minutes=1))) or 0
    active = await db.scalar(select(func.count(Incident.id)).where(Incident.status == "ACTIVE")) or 0
    critical = await db.scalar(select(func.count(Incident.id)).where(Incident.severity_level == "CRITICAL", Incident.status != "RESOLVED")) or 0
    duplicate = await db.scalar(select(func.count(DuplicateObservation.id))) or 0
    online = await db.scalar(select(func.count(Service.id)).where(Service.status == "ONLINE")) or 0
    total = await db.scalar(select(func.count(Service.id))) or 0
    lag = (await kafka_consumer.lag_snapshot())["total"]
    incidents = await db.scalars(select(Incident).options(*incident_options()).order_by(Incident.updated_at.desc()).limit(6))
    return DashboardSummary(
        eventsPerSecond=round(events_per_minute / 60, 2),
        eventsPerMinute=events_per_minute,
        totalEvents=total_events,
        activeIncidents=active,
        criticalIncidents=critical,
        duplicateEvents=duplicate,
        onlineServices=online,
        totalServices=total,
        consumerLag=lag,
        connectedWebsocketClients=connection_manager.connection_count,
        recentIncidents=[serialize_incident(i) for i in incidents],
    )
