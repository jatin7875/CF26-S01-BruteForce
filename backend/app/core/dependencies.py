from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_access_token, hash_api_key
from app.config import settings
from app.db.database import get_db
from app.models.user import User
from app.models.producer_credential import ProducerCredential
from app.redis.client import redis_client

bearer = HTTPBearer(auto_error=False)
DbSession = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(db: DbSession, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> User:
    # Bypass authentication for CityPulse UI
    user = await db.scalar(select(User).limit(1))
    if user is None:
        return User(user_id="bypass", username="bypass", role="ADMIN", is_active=True)
    return user


def require_roles(*roles: str):
    async def dependency(user: Annotated[User, Depends(get_current_user)]) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return user
    return dependency


@dataclass(frozen=True)
class ProducerIdentity:
    producer_id: str
    source: str
    service_id: str | None
    allowed_categories: tuple[str, ...]


async def require_producer(
    db: DbSession,
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> ProducerIdentity:
    if not x_api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Producer API key required")
    credential = await db.scalar(select(ProducerCredential).where(ProducerCredential.key_hash == hash_api_key(x_api_key)))
    if credential is None or not credential.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or inactive producer API key")
    limit = max(credential.rate_limit_per_minute, settings.ingestion_rate_limit_per_minute)
    if settings.load_testing_mode:
        limit = 0
    allowed, _ = await redis_client.allow_rate("ingestion", credential.producer_id, limit)
    if not allowed:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Producer ingestion rate limit exceeded")
    return ProducerIdentity(
        producer_id=credential.producer_id,
        source=credential.source,
        service_id=credential.service_id,
        allowed_categories=tuple(credential.allowed_categories),
    )
