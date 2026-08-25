import json
import logging
from pydantic import ValidationError

from app.db.database import SessionLocal
from app.processors.pipeline import process_pipeline
from app.schemas.event import EventEnvelope
from app.services.metrics_service import get_realtime_metrics
from app.utils.datetime import utc_now
from app.websocket.manager import connection_manager
from app.websocket.messages import EventProcessedData, KafkaMetadata, WebSocketMessage
from app.redis.client import redis_client

logger = logging.getLogger("citypulse.processor")


class InvalidKafkaMessage(ValueError):
    def __init__(self, message: str, value: dict | None = None) -> None:
        super().__init__(message)
        self.value = value or {}


async def process_event_message(*, value: bytes, topic: str, partition: int, offset: int) -> bool:
    try:
        decoded = json.loads(value.decode("utf-8"))
        envelope = EventEnvelope.model_validate(decoded)
    except (UnicodeDecodeError, json.JSONDecodeError, ValidationError) as exc:
        raise InvalidKafkaMessage(str(exc), locals().get("decoded") if isinstance(locals().get("decoded"), dict) else {}) from exc

    logger.info("[PROCESSOR] processing eventId=%s topic=%s partition=%s offset=%s", envelope.event_id, topic, partition, offset)
    result = await process_pipeline(envelope, topic=topic, partition=partition, offset=offset)
    metadata = KafkaMetadata(topic=topic, partition=partition, offset=offset)
    try:
        timestamp = utc_now()
        if result.duplicate:
            await redis_client.increment_metric("duplicates")
            logger.info("[DEDUPLICATION] duplicate suppressed eventId=%s reason=%s", result.event_id, result.deduplication_reason)
            await connection_manager.broadcast(WebSocketMessage(type="DUPLICATE_DETECTED", timestamp=timestamp, data={"eventId": result.event_id, "reason": result.deduplication_reason, "sideEffects": "none"}))
        else:
            await redis_client.increment_metric("processed")
            assert result.event is not None and result.incident is not None
            await connection_manager.broadcast(WebSocketMessage(
                type="EVENT_PROCESSED",
                timestamp=timestamp,
                data=EventProcessedData(event=result.event, kafka=metadata).model_dump(mode="json", by_alias=True),
            ))
            await connection_manager.broadcast(WebSocketMessage(type="EVENT_CORRELATED", timestamp=timestamp, data={"eventId": result.event_id, "incidentId": result.incident.incident_id, "score": result.event.correlation_score, "reasons": result.event.correlation_reasons, "created": result.incident_created}))
            await connection_manager.broadcast(WebSocketMessage(type="INCIDENT_UPDATED", timestamp=timestamp, data={"incident": result.incident.model_dump(mode="json", by_alias=True), "severityChanged": result.severity_changed}))
            await connection_manager.broadcast(WebSocketMessage(type="ROUTING_UPDATED", timestamp=timestamp, data={"incidentId": result.incident.incident_id, "targetServices": list(result.routes)}))
            for delivery in result.delivery_updates:
                await connection_manager.broadcast(WebSocketMessage(type="DELIVERY_STATUS_UPDATED", timestamp=timestamp, data={"incidentId": result.incident.incident_id, **delivery}))
        async with SessionLocal() as db:
            metrics = await get_realtime_metrics(db, connection_manager.connection_count)
        await connection_manager.broadcast(WebSocketMessage(type="METRICS_UPDATED", timestamp=timestamp, data=metrics))
    except Exception:
        logger.exception("[WEBSOCKET] broadcast isolated eventId=%s", envelope.event_id)
    return not result.duplicate
