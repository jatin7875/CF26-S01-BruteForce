import secrets
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select

from app.core.dependencies import DbSession, require_roles
from app.core.security import hash_api_key, hash_password
from app.models.dead_letter_event import DeadLetterEvent
from app.models.producer_credential import ProducerCredential
from app.models.user import User
from app.schemas.admin import AuditLogResponse, ProducerCreate, ProducerCreated, ProducerResponse
from app.schemas.user import UserCreate, UserResponse, UserUpdate
from app.services.audit_service import list_audit_logs, record_audit

router = APIRouter(prefix="/admin", tags=["Administration"])
AdminUser = Annotated[User, Depends(require_roles("ADMIN"))]


@router.get("/users", response_model=list[UserResponse], summary="List CityPulse users")
async def list_users(db: DbSession, _: AdminUser) -> list[UserResponse]:
    return [UserResponse.model_validate(item) for item in await db.scalars(select(User).order_by(User.username))]


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED, summary="Create a CityPulse user")
async def create_user(payload: UserCreate, request: Request, db: DbSession, actor: AdminUser) -> UserResponse:
    if await db.scalar(select(User.id).where((User.username == payload.username) | (User.email == payload.email))):
        raise HTTPException(status_code=409, detail="Username or email already exists")
    item = User(user_id=f"USR-{uuid4().hex[:12].upper()}", username=payload.username, email=str(payload.email), password_hash=hash_password(payload.password), role=payload.role, is_active=True)
    db.add(item)
    await db.flush()
    await record_audit(db, actor_username=actor.username, actor_role=actor.role, action="USER_CREATED", resource_type="user", resource_id=item.user_id, ip_address=request.client.host if request.client else None, request_id=getattr(request.state, "request_id", None), details={"username": item.username, "role": item.role})
    await db.refresh(item)
    return UserResponse.model_validate(item)


@router.patch("/users/{user_id}", response_model=UserResponse, summary="Update role, status, or password")
async def update_user(user_id: str, payload: UserUpdate, request: Request, db: DbSession, actor: AdminUser) -> UserResponse:
    item = await db.scalar(select(User).where(User.user_id == user_id))
    if item is None:
        raise HTTPException(status_code=404, detail="User not found")
    if item.id == actor.id and payload.is_active is False:
        raise HTTPException(status_code=409, detail="An administrator cannot disable their own account")
    changes: dict[str, object] = {}
    if payload.role is not None:
        item.role = payload.role
        changes["role"] = payload.role
    if payload.is_active is not None:
        item.is_active = payload.is_active
        changes["isActive"] = payload.is_active
    if payload.password is not None:
        item.password_hash = hash_password(payload.password)
        changes["passwordRotated"] = True
    await record_audit(db, actor_username=actor.username, actor_role=actor.role, action="USER_UPDATED", resource_type="user", resource_id=item.user_id, ip_address=request.client.host if request.client else None, request_id=getattr(request.state, "request_id", None), details=changes)
    await db.refresh(item)
    return UserResponse.model_validate(item)


@router.get("/audit-logs", response_model=list[AuditLogResponse], summary="Inspect durable security and operations audit logs")
async def audit_logs(db: DbSession, _: AdminUser, limit: Annotated[int, Query(ge=1, le=500)] = 100) -> list[AuditLogResponse]:
    return [AuditLogResponse.model_validate(item) for item in await list_audit_logs(db, limit)]


@router.get("/producers", response_model=list[ProducerResponse], summary="List event producers")
async def list_producers(db: DbSession, _: AdminUser) -> list[ProducerResponse]:
    return [ProducerResponse.model_validate(item) for item in await db.scalars(select(ProducerCredential).order_by(ProducerCredential.producer_id))]


@router.post("/producers", response_model=ProducerCreated, status_code=status.HTTP_201_CREATED, summary="Create a producer and return its API key once")
async def create_producer(payload: ProducerCreate, request: Request, db: DbSession, actor: AdminUser) -> ProducerCreated:
    if await db.scalar(select(ProducerCredential.id).where(ProducerCredential.producer_id == payload.producer_id)):
        raise HTTPException(status_code=409, detail="Producer ID already exists")
    api_key = f"cp_{secrets.token_urlsafe(32)}"
    item = ProducerCredential(**payload.model_dump(), key_hash=hash_api_key(api_key), is_active=True)
    db.add(item)
    await db.flush()
    await record_audit(db, actor_username=actor.username, actor_role=actor.role, action="PRODUCER_CREATED", resource_type="producer", resource_id=item.producer_id, ip_address=request.client.host if request.client else None, request_id=getattr(request.state, "request_id", None), details={"source": item.source, "categories": item.allowed_categories})
    await db.refresh(item)
    return ProducerCreated(**ProducerResponse.model_validate(item).model_dump(), apiKey=api_key)


@router.get("/dead-letters", summary="Inspect persisted malformed Kafka events")
async def dead_letters(db: DbSession, _: AdminUser, limit: Annotated[int, Query(ge=1, le=500)] = 100) -> list[dict]:
    rows = await db.scalars(select(DeadLetterEvent).order_by(DeadLetterEvent.failed_at.desc()).limit(limit))
    return [{"eventId": row.event_id, "reason": row.reason, "topic": row.original_topic, "partition": row.original_partition, "offset": row.original_offset, "failedAt": row.failed_at, "payload": row.payload} for row in rows]
