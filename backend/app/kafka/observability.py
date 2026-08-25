import logging

from aiokafka.admin import AIOKafkaAdminClient

from app.config import settings

logger = logging.getLogger("citypulse.kafka.observability")


async def active_consumer_count() -> int:
    admin = AIOKafkaAdminClient(bootstrap_servers=settings.kafka_servers, client_id=f"{settings.kafka_client_id}-metrics")
    try:
        await admin.start()
        groups = await admin.describe_consumer_groups([settings.kafka_consumer_group])
        return sum(len(group.members) for group in groups if group.group_id == settings.kafka_consumer_group)
    except Exception:
        logger.warning("[KAFKA] consumer group membership unavailable", exc_info=True)
        return 1 if settings.kafka_embedded_consumer else 0
    finally:
        try:
            await admin.close()
        except Exception:
            pass
