import json
import logging

from aiokafka import AIOKafkaProducer
from aiokafka.errors import KafkaError

from app.config import settings
from app.schemas.event import EventEnvelope

logger = logging.getLogger("citypulse.kafka.producer")


class KafkaProducerService:
    def __init__(self) -> None:
        self._producer: AIOKafkaProducer | None = None
        self.connected = False

    async def start(self) -> None:
        if self._producer is not None:
            return
        producer = AIOKafkaProducer(
            bootstrap_servers=settings.kafka_servers,
            client_id=settings.kafka_client_id,
            enable_idempotence=True,
            value_serializer=lambda value: json.dumps(value, separators=(",", ":")).encode("utf-8"),
            key_serializer=lambda value: value.encode("utf-8"),
            request_timeout_ms=10_000,
        )
        try:
            await producer.start()
        except Exception:
            await producer.stop()
            self.connected = False
            raise
        self._producer = producer
        self.connected = True
        logger.info("[KAFKA] producer connected to %s", settings.kafka_bootstrap_servers)

    async def publish_event(self, envelope: EventEnvelope):
        if self._producer is None:
            await self.start()
        assert self._producer is not None
        try:
            metadata = await self._producer.send_and_wait(
                settings.kafka_city_events_topic,
                envelope.model_dump(mode="json", by_alias=True),
                key=envelope.source,
            )
        except KafkaError:
            self.connected = False
            logger.exception("[KAFKA] publish failed eventId=%s", envelope.event_id)
            raise
        self.connected = True
        logger.info(
            "[KAFKA] published eventId=%s topic=%s partition=%s offset=%s",
            envelope.event_id,
            metadata.topic,
            metadata.partition,
            metadata.offset,
        )
        return metadata

    async def publish_dead_letter(self, value: dict, error: str, *, original_topic: str | None = None, original_partition: int | None = None, original_offset: int | None = None) -> None:
        if self._producer is None:
            await self.start()
        assert self._producer is not None
        await self._producer.send_and_wait(
            settings.kafka_dead_letter_topic,
            {"message": value, "error": error, "originalTopic": original_topic, "originalPartition": original_partition, "originalOffset": original_offset},
            key=str(value.get("eventId", "unknown")),
        )

    async def stop(self) -> None:
        if self._producer is not None:
            await self._producer.stop()
        self._producer = None
        self.connected = False


kafka_producer = KafkaProducerService()
