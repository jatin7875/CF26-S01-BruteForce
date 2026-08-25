from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select

from app.core.dependencies import DbSession, get_current_user
from app.core.security import create_access_token, verify_password
from app.models.user import User
from app.schemas.auth import LoginRequest, TokenResponse
from app.schemas.user import UserResponse
from app.config import settings
from app.redis.client import redis_client
from app.services.audit_service import record_audit

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse, summary="Authenticate a CityPulse operator")
async def login(payload: LoginRequest, request: Request, db: DbSession) -> TokenResponse:
    ip_address = request.client.host if request.client else "unknown"
    allowed, _ = await redis_client.allow_rate("login", ip_address, settings.login_rate_limit_per_minute)
    if not allowed:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many login attempts; try again shortly")
    user = await db.scalar(select(User).where(User.username == payload.username))
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        await record_audit(db, actor_username=payload.username, actor_role="UNKNOWN", action="LOGIN_FAILED", resource_type="authentication", ip_address=ip_address, request_id=getattr(request.state, "request_id", None), details={"reason": "invalid credentials"})
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")
    await record_audit(db, actor_username=user.username, actor_role=user.role, action="LOGIN_SUCCEEDED", resource_type="authentication", resource_id=user.user_id, ip_address=ip_address, request_id=getattr(request.state, "request_id", None))
    return TokenResponse(accessToken=create_access_token(user.username, user.role), user=UserResponse.model_validate(user))


@router.get("/me", response_model=UserResponse, summary="Get the authenticated user")
async def me(user: Annotated[User, Depends(get_current_user)]) -> UserResponse:
    """Resolve the bearer token and return the active CityPulse account."""
    return UserResponse.model_validate(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="End the current browser session")
async def logout(request: Request, db: DbSession, user: Annotated[User, Depends(get_current_user)]) -> None:
    """JWT access tokens are stateless; clients discard the token and the action is audited."""
    await record_audit(db, actor_username=user.username, actor_role=user.role, action="LOGOUT", resource_type="authentication", resource_id=user.user_id, ip_address=request.client.host if request.client else None, request_id=getattr(request.state, "request_id", None))
