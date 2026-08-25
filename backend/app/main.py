import asyncio
import logging
from contextlib import asynccontextmanager
from time import perf_counter
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api import admin, auth, dashboard, events, incidents, load_tests, metrics, provenance, replay, services, websocket, citizen_reports, data_sources
from app.config import settings
from app.db.database import SessionLocal, engine
from app.db.runtime_seed import ensure_runtime_producer
from app.core.dependencies import get_current_user
from app.kafka.consumer import kafka_consumer
from app.kafka.producer import kafka_producer
from app.kafka.topics import ensure_topics, kafka_is_available
from app.redis.client import redis_client
from app.websocket.manager import connection_manager
from app.models.rejected_event import RejectedEvent
from app.utils.datetime import utc_now

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("citypulse")


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        await ensure_topics()
        await kafka_producer.start()
    except Exception:
        logger.exception("[KAFKA] startup unavailable; API remains online in degraded mode")
    try:
        await redis_client.start()
    except Exception:
        logger.exception("[REDIS] startup unavailable; PostgreSQL deduplication fallback remains active")
    await ensure_runtime_producer()
    if settings.kafka_embedded_consumer:
        kafka_consumer.start_background()
        for _ in range(60):
            if kafka_consumer.connected:
                break
            await asyncio.sleep(0.05)
    yield
    await kafka_consumer.stop()
    await kafka_producer.stop()
    await redis_client.stop()
    await engine.dispose()


app = FastAPI(
    title=settings.app_name,
    version="5.0.0",
    debug=settings.debug,
    description="CityPulse Phase 5: authenticated event fabric, durable incident intelligence, provenance, isolated replay, recovery, and measured operations.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.frontend_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-API-Key", "X-Request-ID"],
    expose_headers=["X-Request-ID"],
)


@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", "").strip()[:80] or uuid4().hex
    request.state.request_id = request_id
    content_length = request.headers.get("content-length")
    if request.url.path == f"{settings.api_prefix}/events" and content_length and int(content_length) > settings.max_event_payload_bytes:
        return JSONResponse(status_code=413, content={"detail": "Event payload exceeds configured size limit"}, headers={"X-Request-ID": request_id})
    started = perf_counter()
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    logger.info("requestId=%s method=%s path=%s status=%s durationMs=%.2f", request_id, request.method, request.url.path, response.status_code, (perf_counter() - started) * 1000)
    return response


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    if request.url.path == f"{settings.api_prefix}/events":
        errors = [{"location": ".".join(str(part) for part in item["loc"]), "message": item["msg"]} for item in exc.errors()]
        try:
            async with SessionLocal() as session:
                session.add(RejectedEvent(event_id=None, producer_id=None, reason="event schema validation failed", rejected_at=utc_now(), request_id=getattr(request.state, "request_id", None), details={"errors": errors[:20]}))
                await session.commit()
            await redis_client.increment_metric("rejected")
        except Exception:
            logger.exception("requestId=%s unable to persist rejected event", getattr(request.state, "request_id", None))
        return JSONResponse(status_code=422, content={"detail": "Invalid event payload", "errors": errors}, headers={"X-Request-ID": getattr(request.state, "request_id", "")})
    return JSONResponse(status_code=422, content={"detail": "Request validation failed", "errors": exc.errors()})


@app.get(f"{settings.api_prefix}/health", tags=["System"], summary="Check database, Kafka, and WebSocket health")
async def health() -> dict:
    try:
        async with SessionLocal() as session:
            await session.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database connection unavailable") from exc
    broker_ready = await kafka_is_available()
    consumer_ready = kafka_consumer.connected if settings.kafka_embedded_consumer else True
    kafka_ready = broker_ready and consumer_ready
    redis_ready = await redis_client.ping()
    status_value = "healthy" if kafka_ready and redis_ready else "degraded"
    return {
        "status": status_value,
        "service": settings.app_name,
        "database": "connected",
        "kafka": "connected" if kafka_ready else "disconnected",
        "redis": "connected" if redis_ready else "disconnected",
        "websocket": "available" if settings.websocket_enabled else "disabled",
        "websocketClients": connection_manager.connection_count,
        "components": {
            "database": {"status": "healthy", "required": True},
            "kafka": {"status": "healthy" if kafka_ready else "unavailable", "required": True, "producer": kafka_producer.connected, "consumer": consumer_ready},
            "redis": {"status": "healthy" if redis_ready else "degraded", "required": False, "fallback": "PostgreSQL uniqueness"},
            "eventProcessor": {"status": "healthy" if consumer_ready else "unavailable", "required": settings.kafka_embedded_consumer},
            "websocket": {"status": "healthy" if settings.websocket_enabled else "disabled", "clients": connection_manager.connection_count},
        },
    }


@app.get(f"{settings.api_prefix}/live", tags=["System"], summary="Liveness probe")
async def live() -> dict[str, str]:
    return {"status": "alive"}


@app.get(f"{settings.api_prefix}/ready", tags=["System"], summary="Readiness probe")
async def ready() -> JSONResponse:
    database_ready = True
    try:
        async with SessionLocal() as session:
            await session.execute(text("SELECT 1"))
    except Exception:
        database_ready = False
    kafka_ready = await kafka_is_available() and (kafka_consumer.connected if settings.kafka_embedded_consumer else True)
    payload = {"status": "ready" if database_ready and kafka_ready else "not-ready", "database": database_ready, "kafka": kafka_ready, "redis": await redis_client.ping()}
    return JSONResponse(status_code=200 if database_ready and kafka_ready else 503, content=payload)


for router in (auth.router, events.router, citizen_reports.router):
    app.include_router(router, prefix=settings.api_prefix)
for router in (provenance.router, incidents.router, services.router, dashboard.router, metrics.router, replay.router, load_tests.router, data_sources.router):
    app.include_router(router, prefix=settings.api_prefix)
app.include_router(admin.router, prefix=settings.api_prefix)
app.include_router(websocket.router)
