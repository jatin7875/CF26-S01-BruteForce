import asyncio
import logging

from aiokafka.admin import AIOKafkaAdminClient, NewTopic
from aiokafka.errors import TopicAlreadyExistsError

from app.config import settings

logger = logging.getLogger("citypulse.kafka.topics")

TOPICS = (
    (settings.kafka_city_events_topic, 3),
    (settings.kafka_dead_letter_topic, 1),
)


async def ensure_topics() -> list[str]:
    admin = AIOKafkaAdminClient(
        bootstrap_servers=settings.kafka_servers,
        client_id=f"{settings.kafka_client_id}-topic-admin",
    )
    await admin.start()
    try:
        existing = await admin.list_topics()
        missing = [NewTopic(name=name, num_partitions=partitions, replication_factor=1) for name, partitions in TOPICS if name not in existing]
        if missing:
            try:
                await admin.create_topics(missing)
            except TopicAlreadyExistsError:
                pass
        available = sorted(set(existing) | {topic.name for topic in missing})
        logger.info("[KAFKA] topics ready: %s", ", ".join(available))
        return available
    finally:
        await admin.close()


async def kafka_is_available() -> bool:
    """Actively probe the broker instead of trusting a stale client flag."""
    admin = AIOKafkaAdminClient(
        bootstrap_servers=settings.kafka_servers,
        client_id=f"{settings.kafka_client_id}-health",
        request_timeout_ms=1_500,
    )
    try:
        await asyncio.wait_for(admin.start(), timeout=2)
        await asyncio.wait_for(admin.list_topics(), timeout=2)
        return True
    except Exception:
        return False
    finally:
        try:
            await admin.close()
        except Exception:
            pass
