import logging

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.config import settings
from app.redis.keys import metrics_key, processed_event_key, rate_limit_key

logger = logging.getLogger("citypulse.redis")


class RedisClient:
    def __init__(self) -> None:
        self.client: Redis | None = None
        self.connected = False

    async def start(self) -> None:
        if self.client is None:
            self.client = Redis.from_url(
                settings.redis_url,
                decode_responses=True,
                protocol=2,
                socket_connect_timeout=1,
                socket_timeout=1,
            )
        await self.client.ping()
        self.connected = True
        logger.info("[REDIS] connected")

    async def ping(self) -> bool:
        try:
            if self.client is None:
                await self.start()
            assert self.client is not None
            await self.client.ping()
            self.connected = True
            return True
        except RedisError:
            self.connected = False
            return False

    async def claim_event(self, event_id: str, token: str) -> bool:
        if self.client is None:
            await self.start()
        assert self.client is not None
        claimed = await self.client.set(
            processed_event_key(event_id),
            token,
            nx=True,
            ex=settings.dedup_ttl_seconds,
        )
        self.connected = True
        return bool(claimed)

    async def release_claim(self, event_id: str, token: str) -> None:
        if self.client is None:
            return
        script = """
        if redis.call('get', KEYS[1]) == ARGV[1] then
          return redis.call('del', KEYS[1])
        end
        return 0
        """
        try:
            await self.client.eval(script, 1, processed_event_key(event_id), token)
        except RedisError:
            self.connected = False

    async def increment_metric(self, name: str, amount: int = 1) -> int | None:
        try:
            if self.client is None:
                await self.start()
            assert self.client is not None
            value = await self.client.incrby(metrics_key(name), amount)
            self.connected = True
            return int(value)
        except RedisError:
            self.connected = False
            logger.warning("[REDIS] metric increment unavailable metric=%s", name)
            return None

    async def metric_value(self, name: str) -> int | None:
        try:
            if self.client is None:
                await self.start()
            assert self.client is not None
            value = await self.client.get(metrics_key(name))
            self.connected = True
            return int(value) if value is not None else 0
        except (RedisError, ValueError):
            self.connected = False
            return None

    async def allow_rate(self, scope: str, identity: str, limit: int) -> tuple[bool, int]:
        """Use a one-minute fixed window. Redis failure is fail-open; durable correctness stays in PostgreSQL."""
        if limit <= 0:
            return True, 0
        import time

        window = int(time.time() // 60)
        try:
            if self.client is None:
                await self.start()
            assert self.client is not None
            key = rate_limit_key(scope, identity, window)
            pipe = self.client.pipeline(transaction=True)
            pipe.incr(key)
            pipe.expire(key, 65)
            count, _ = await pipe.execute()
            self.connected = True
            return int(count) <= limit, max(0, limit - int(count))
        except RedisError:
            self.connected = False
            logger.warning("[REDIS] rate limit unavailable scope=%s; allowing request", scope)
            return True, limit

    async def stop(self) -> None:
        if self.client is not None:
            await self.client.aclose()
        self.client = None
        self.connected = False


redis_client = RedisClient()
