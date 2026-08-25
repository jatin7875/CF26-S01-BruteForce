import asyncio
import logging

from aiokafka import AIOKafkaConsumer, TopicPartition

from app.config import settings
from app.kafka.producer import kafka_producer
from app.kafka.topics import ensure_topics
from app.processors.event_processor import InvalidKafkaMessage, process_event_message
from app.db.database import SessionLocal
from app.models.dead_letter_event import DeadLetterEvent
from app.utils.datetime import utc_now

logger = logging.getLogger("citypulse.kafka.consumer")


class KafkaConsumerRunner:
    def __init__(self) -> None:
        self.connected = False
        self._task: asyncio.Task | None = None
        self._stopping = asyncio.Event()
        self._consumer: AIOKafkaConsumer | None = None
        self._processing_attempts: dict[tuple[str, int, int], int] = {}

    async def _dead_letter(self, *, value: dict, reason: str, topic: str, partition: int, offset: int) -> None:
        async with SessionLocal() as db:
            db.add(DeadLetterEvent(event_id=str(value.get("eventId")) if value.get("eventId") else None, reason=reason[:500], original_topic=topic, original_partition=partition, original_offset=offset, failed_at=utc_now(), payload=value))
            await db.commit()
        await kafka_producer.publish_dead_letter(value, reason, original_topic=topic, original_partition=partition, original_offset=offset)

    def start_background(self) -> None:
        if self._task is None or self._task.done():
            self._stopping.clear()
            self._task = asyncio.create_task(self.run_forever(), name="citypulse-kafka-consumer")

    async def run_forever(self) -> None:
        while not self._stopping.is_set():
            consumer = AIOKafkaConsumer(
                settings.kafka_city_events_topic,
                bootstrap_servers=settings.kafka_servers,
                client_id=f"{settings.kafka_client_id}-consumer",
                group_id=settings.kafka_consumer_group,
                enable_auto_commit=False,
                auto_offset_reset="earliest",
            )
            self._consumer = consumer
            try:
                await consumer.start()
                self.connected = True
                logger.info("[KAFKA] consumer connected group=%s", settings.kafka_consumer_group)
                async for message in consumer:
                    if self._stopping.is_set():
                        break
                    partition = TopicPartition(message.topic, message.partition)
                    try:
                        await process_event_message(value=message.value, topic=message.topic, partition=message.partition, offset=message.offset)
                    except InvalidKafkaMessage as exc:
                        logger.error("[PROCESSOR] malformed topic=%s partition=%s offset=%s error=%s", message.topic, message.partition, message.offset, exc)
                        try:
                            await self._dead_letter(value=exc.value, reason=str(exc), topic=message.topic, partition=message.partition, offset=message.offset)
                        except Exception:
                            logger.exception("[KAFKA] dead-letter publish failed offset=%s", message.offset)
                        await consumer.commit({partition: message.offset + 1})
                    except asyncio.CancelledError:
                        raise
                    except Exception:
                        key = (message.topic, message.partition, message.offset)
                        attempts = self._processing_attempts.get(key, 0) + 1
                        self._processing_attempts[key] = attempts
                        logger.exception("[PROCESSOR] failure topic=%s partition=%s offset=%s attempt=%s", message.topic, message.partition, message.offset, attempts)
                        if attempts >= settings.kafka_max_processing_retries:
                            reason = f"processing failed after {attempts} attempts"
                            try:
                                import json
                                value = json.loads(message.value.decode("utf-8"))
                                if not isinstance(value, dict):
                                    value = {"rawType": type(value).__name__}
                            except Exception:
                                value = {"raw": "unparseable"}
                            await self._dead_letter(value=value, reason=reason, topic=message.topic, partition=message.partition, offset=message.offset)
                            await consumer.commit({partition: message.offset + 1})
                            self._processing_attempts.pop(key, None)
                        else:
                            consumer.seek(partition, message.offset)
                            await asyncio.sleep(settings.kafka_retry_seconds * attempts)
                    else:
                        await consumer.commit({partition: message.offset + 1})
                        self._processing_attempts.pop((message.topic, message.partition, message.offset), None)
            except asyncio.CancelledError:
                raise
            except Exception:
                self.connected = False
                if not self._stopping.is_set():
                    logger.exception("[KAFKA] consumer unavailable; retrying")
                    await asyncio.sleep(settings.kafka_retry_seconds)
            finally:
                self.connected = False
                try:
                    await consumer.stop()
                except Exception:
                    logger.exception("[KAFKA] consumer shutdown error")
                self._consumer = None

    async def stop(self) -> None:
        self._stopping.set()
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self._task = None
        self.connected = False

    async def lag_snapshot(self) -> dict:
        consumer = self._consumer
        if consumer is None or not self.connected:
            return {"total": 0, "partitions": [], "available": False}
        assignments = tuple(consumer.assignment())
        if not assignments:
            return {"total": 0, "partitions": [], "available": True}
        end_offsets = await consumer.end_offsets(assignments)
        rows = []
        total = 0
        for partition in sorted(assignments, key=lambda item: item.partition):
            position = await consumer.position(partition)
            end = end_offsets.get(partition, position)
            lag = max(0, end - position)
            total += lag
            rows.append({"topic": partition.topic, "partition": partition.partition, "position": position, "endOffset": end, "lag": lag})
        return {"total": total, "partitions": rows, "available": True}


kafka_consumer = KafkaConsumerRunner()


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    await ensure_topics()
    try:
        await kafka_consumer.run_forever()
    finally:
        await kafka_consumer.stop()
        await kafka_producer.stop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
