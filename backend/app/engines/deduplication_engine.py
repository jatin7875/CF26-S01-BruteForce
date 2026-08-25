from dataclasses import dataclass
from uuid import uuid4

from redis.exceptions import RedisError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event
from app.redis.client import redis_client


@dataclass(frozen=True)
class DeduplicationDecision:
    is_duplicate: bool
    token: str
    redis_claimed: bool
    reason: str


async def check_and_claim(db: AsyncSession, event_id: str) -> DeduplicationDecision:
    token = uuid4().hex
    try:
        claimed = await redis_client.claim_event(event_id, token)
        return DeduplicationDecision(not claimed, token, claimed, "redis-setnx" if claimed else "redis-existing-key")
    except RedisError:
        redis_client.connected = False
        existing = await db.scalar(select(Event.id).where(Event.event_id == event_id))
        return DeduplicationDecision(existing is not None, token, False, "postgresql-fallback")


async def release_failed_claim(event_id: str, decision: DeduplicationDecision) -> None:
    if decision.redis_claimed:
        await redis_client.release_claim(event_id, decision.token)
