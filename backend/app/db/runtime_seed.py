from sqlalchemy import select

from app.config import settings
from app.core.security import hash_api_key
from app.db.database import SessionLocal
from app.models.producer_credential import ProducerCredential


async def ensure_runtime_producer() -> None:
    """Register the configured demo producer without ever storing its plaintext key."""
    if not settings.simulator_api_key:
        return
    key_hash = hash_api_key(settings.simulator_api_key)
    async with SessionLocal() as db:
        existing = await db.scalar(select(ProducerCredential).where(ProducerCredential.producer_id == "demo-simulators"))
        if existing is None:
            db.add(ProducerCredential(
                producer_id="demo-simulators",
                name="CityPulse controlled demo simulators",
                key_hash=key_hash,
                source="*",
                service_id="SIMULATOR",
                allowed_categories=["TRAFFIC", "EMERGENCY", "WEATHER", "CITIZEN", "UTILITY", "TRANSPORT"],
                rate_limit_per_minute=settings.ingestion_rate_limit_per_minute,
                is_active=True,
            ))
        else:
            existing.key_hash = key_hash
            existing.allowed_categories = ["TRAFFIC", "EMERGENCY", "WEATHER", "CITIZEN", "UTILITY", "TRANSPORT"]
            existing.rate_limit_per_minute = settings.ingestion_rate_limit_per_minute
            existing.is_active = True
        await db.commit()
