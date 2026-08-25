import logging
from dataclasses import dataclass, field
from time import perf_counter

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db.database import SessionLocal
from app.engines.correlation_engine import correlate
from app.engines.deduplication_engine import DeduplicationDecision, check_and_claim, release_failed_claim
from app.engines.delivery_engine import create_missing_deliveries
from app.engines.routing_engine import select_targets
from app.engines.severity_engine import recalculate
from app.models.duplicate_observation import DuplicateObservation
from app.models.event import Event
from app.models.incident_event import IncidentEvent
from app.processors.normalization import normalize_event
from app.schemas.event import EventEnvelope, EventResponse
from app.schemas.incident import IncidentDetail
from app.services.event_service import serialize_event
from app.services.incident_service import get_incident
from app.services.provenance_service import record_step
from app.utils.datetime import utc_now

logger = logging.getLogger("citypulse.pipeline")


@dataclass(frozen=True)
class PipelineResult:
    event_id: str
    duplicate: bool
    event: EventResponse | None = None
    incident: IncidentDetail | None = None
    incident_created: bool = False
    severity_changed: bool = False
    routes: tuple[str, ...] = ()
    delivery_updates: list[dict] = field(default_factory=list)
    processing_duration_ms: float = 0
    deduplication_reason: str = ""


async def _observe_duplicate(
    event_id: str,
    source: str,
    reason: str,
    *,
    topic: str,
    partition: int,
    offset: int,
) -> EventResponse | None:
    async with SessionLocal() as db:
        existing = await db.scalar(select(Event).where(Event.event_id == event_id))
        now = utc_now()
        db.add(DuplicateObservation(
            event_id=event_id,
            source=source,
            observed_at=now,
            details={"reason": reason, "sideEffects": "suppressed"},
            kafka_topic=topic,
            kafka_partition=partition,
            kafka_offset=offset,
        ))
        record_step(
            db,
            event_id=event_id,
            incident_id=existing.correlation_id if existing else None,
            stage="DUPLICATE_DETECTED",
            component="Redis SETNX + PostgreSQL safety net",
            timestamp=now,
            details={"duplicate": True, "reason": reason, "sideEffects": "none"},
            kafka_topic=topic,
            kafka_partition=partition,
            kafka_offset=offset,
        )
        await db.commit()
        return serialize_event(existing) if existing else None


async def process_pipeline(
    envelope: EventEnvelope,
    *,
    topic: str,
    partition: int,
    offset: int,
) -> PipelineResult:
    started = perf_counter()
    normalized = normalize_event(envelope)
    decision: DeduplicationDecision | None = None

    async with SessionLocal() as db:
        try:
            decision = await check_and_claim(db, normalized.event_id)
            if decision.is_duplicate:
                await db.rollback()
                existing = await _observe_duplicate(
                    normalized.event_id,
                    normalized.source,
                    decision.reason,
                    topic=topic,
                    partition=partition,
                    offset=offset,
                )
                return PipelineResult(
                    event_id=normalized.event_id,
                    duplicate=True,
                    event=existing,
                    processing_duration_ms=round((perf_counter() - started) * 1000, 3),
                    deduplication_reason=decision.reason,
                )

            event = Event(
                event_id=normalized.event_id,
                event_type=normalized.event_type,
                category=normalized.category,
                source=normalized.source,
                event_time=normalized.event_time,
                received_at=normalized.received_at,
                latitude=normalized.location.lat,
                longitude=normalized.location.lng,
                location_name=normalized.location.name,
                severity=normalized.severity,
                schema_version=normalized.schema_version,
                correlation_id=normalized.correlation_id,
                payload=normalized.payload,
                sequence_number=normalized.sequence_number,
                event_metadata=normalized.event_metadata,
                is_late=normalized.is_late,
                lateness_seconds=normalized.lateness_seconds,
                correlation_reasons=[],
                status="PROCESSING",
                kafka_topic=topic,
                kafka_partition=partition,
                kafka_offset=offset,
                is_duplicate=False,
            )
            db.add(event)
            await db.flush()

            record_step(db, event_id=event.event_id, stage="GENERATED", component=event.source, timestamp=event.event_time, details={"eventType": event.event_type})
            record_step(db, event_id=event.event_id, stage="RECEIVED", component="FastAPI Event Gateway", timestamp=event.received_at, details={"schemaVersion": event.schema_version})
            record_step(db, event_id=event.event_id, stage="VALIDATED", component="Pydantic Schema Validator", details={"supportedSchemaVersion": event.schema_version})
            record_step(db, event_id=event.event_id, stage="NORMALIZED", component="Normalization Processor", details={"normalizedEventType": event.event_type, "isLate": event.is_late, "latenessSeconds": event.lateness_seconds})
            record_step(db, event_id=event.event_id, stage="KAFKA_PUBLISHED", component=f"Kafka · {topic}", details={"partition": partition, "offset": offset}, kafka_topic=topic, kafka_partition=partition, kafka_offset=offset)
            record_step(db, event_id=event.event_id, stage="KAFKA_CONSUMED", component="Python Event Consumer", details={"consumerOffset": offset}, kafka_topic=topic, kafka_partition=partition, kafka_offset=offset)
            record_step(db, event_id=event.event_id, stage="DEDUPLICATION_CHECKED", component="Redis SETNX + PostgreSQL safety net", details={"duplicate": False, "reason": decision.reason})

            correlation = await correlate(db, normalized)
            event.correlation_id = correlation.incident.incident_id
            event.correlation_score = correlation.score
            event.correlation_reasons = correlation.reasons
            db.add(IncidentEvent(
                incident_id=correlation.incident.id,
                event_id=event.id,
                correlation_score=correlation.score,
                correlation_reasons=correlation.reasons,
            ))
            await db.flush()
            record_step(
                db,
                event_id=event.event_id,
                incident_id=correlation.incident.incident_id,
                stage="CORRELATED",
                component="Spatial-temporal Correlation Engine",
                details={"score": correlation.score, "reasons": correlation.reasons, "incidentCreated": correlation.created, "distanceKm": correlation.distance_km, "timeDifferenceSeconds": correlation.time_difference_seconds},
            )
            record_step(db, event_id=event.event_id, incident_id=correlation.incident.incident_id, stage="INCIDENT_CREATED" if correlation.created else "INCIDENT_ATTACHED", component="Incident Correlation Engine", details={"incidentId": correlation.incident.incident_id, "created": correlation.created})

            previous_score = correlation.incident.severity_score
            score, level, contributors = await recalculate(db, correlation.incident)
            record_step(db, event_id=event.event_id, incident_id=correlation.incident.incident_id, stage="SEVERITY_CALCULATED", component="Deterministic Severity Engine", details={"score": score, "level": level, "contributors": contributors})

            routes = select_targets(correlation.incident)
            record_step(db, event_id=event.event_id, incident_id=correlation.incident.incident_id, stage="ROUTING_COMPLETED", component="Central Routing Engine", details={"incidentType": correlation.incident.incident_type, "targets": list(routes)})
            record_step(db, event_id=event.event_id, incident_id=correlation.incident.incident_id, stage="SERVICE_TARGETS_SELECTED", component="Selective Service Router", details={"targetServices": list(routes)})
            deliveries = await create_missing_deliveries(db, correlation.incident, event, routes)
            delivery_updates = [{"deliveryId": item.delivery_id, "status": item.status, "serviceId": item.target_service.service_id} for item in deliveries]
            record_step(db, event_id=event.event_id, incident_id=correlation.incident.incident_id, stage="DELIVERY_ATTEMPTED", component="Service Delivery Engine", details={"created": len(deliveries), "delivered": sum(item.status == "DELIVERED" for item in deliveries), "pending": sum(item.status == "PENDING" for item in deliveries)})
            for delivery in deliveries:
                record_step(db, event_id=event.event_id, incident_id=correlation.incident.incident_id, stage=f"DELIVERY_{delivery.status}", component="Service Delivery Engine", status="SUCCESS" if delivery.status == "DELIVERED" else "PENDING", details={"deliveryId": delivery.delivery_id, "serviceId": delivery.target_service.service_id, "attemptCount": delivery.attempt_count, "error": delivery.error_message})

            duration_ms = round((perf_counter() - started) * 1000, 3)
            event.status = "PROCESSED"
            event.processed_at = utc_now()
            event.processing_duration_ms = duration_ms
            record_step(db, event_id=event.event_id, incident_id=correlation.incident.incident_id, stage="PROCESSING_COMPLETE", component="CityPulse Intelligent Backend", timestamp=event.processed_at, duration_ms=duration_ms, details={"status": event.status})
            await db.commit()

            event_response = serialize_event(event)
            incident_detail = await get_incident(db, correlation.incident.incident_id)
            return PipelineResult(
                event_id=event.event_id,
                duplicate=False,
                event=event_response,
                incident=incident_detail,
                incident_created=correlation.created,
                severity_changed=previous_score != score,
                routes=routes,
                delivery_updates=delivery_updates,
                processing_duration_ms=duration_ms,
                deduplication_reason=decision.reason,
            )
        except IntegrityError:
            await db.rollback()
            existing = await db.scalar(select(Event.id).where(Event.event_id == normalized.event_id))
            if existing is None:
                if decision is not None:
                    await release_failed_claim(normalized.event_id, decision)
                raise
            event_response = await _observe_duplicate(
                normalized.event_id,
                normalized.source,
                "postgresql-unique-constraint",
                topic=topic,
                partition=partition,
                offset=offset,
            )
            return PipelineResult(
                event_id=normalized.event_id,
                duplicate=True,
                event=event_response,
                processing_duration_ms=round((perf_counter() - started) * 1000, 3),
                deduplication_reason="postgresql-unique-constraint",
            )
        except Exception:
            await db.rollback()
            if decision is not None:
                await release_failed_claim(normalized.event_id, decision)
            raise
