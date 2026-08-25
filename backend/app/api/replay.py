from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.core.dependencies import DbSession, require_roles
from app.models.user import User
from app.schemas.replay import ReplayCreate, ReplaySeek, ReplaySessionResponse, ReplaySpeed
from app.services.audit_service import record_audit
from app.services.incident_service import get_incident
from app.services.replay_service import create_session, get_session, replay_manager, serialize_session

router = APIRouter(prefix="/replay", tags=["Replay"])
ReplayOperator = Annotated[User, Depends(require_roles("ADMIN", "OPERATOR"))]


@router.post("", response_model=ReplaySessionResponse, status_code=201, summary="Create an isolated replay session")
async def create(payload: ReplayCreate, request: Request, db: DbSession, actor: ReplayOperator) -> ReplaySessionResponse:
    session = await create_session(db, payload, actor.username)
    await record_audit(db, actor_username=actor.username, actor_role=actor.role, action="REPLAY_CREATED", resource_type="replay", resource_id=session.replay_id, ip_address=request.client.host if request.client else None, request_id=getattr(request.state, "request_id", None), details={"incidentId": session.incident_id, "speed": session.speed})
    return session


@router.get("/{replay_id}", response_model=ReplaySessionResponse, summary="Get replay session state")
async def get(replay_id: str, db: DbSession) -> ReplaySessionResponse:
    return serialize_session(await get_session(db, replay_id))


async def _action_audit(db: DbSession, request: Request, actor: User, replay_id: str, action: str, details: dict | None = None) -> None:
    await record_audit(db, actor_username=actor.username, actor_role=actor.role, action=action, resource_type="replay", resource_id=replay_id, ip_address=request.client.host if request.client else None, request_id=getattr(request.state, "request_id", None), details=details)


@router.post("/{replay_id}/play", response_model=ReplaySessionResponse, summary="Play or resume replay")
async def play(replay_id: str, request: Request, db: DbSession, actor: ReplayOperator) -> ReplaySessionResponse:
    response = await replay_manager.play(replay_id)
    await _action_audit(db, request, actor, replay_id, "REPLAY_PLAYED")
    return response


@router.post("/{replay_id}/pause", response_model=ReplaySessionResponse, summary="Pause replay")
async def pause(replay_id: str, request: Request, db: DbSession, actor: ReplayOperator) -> ReplaySessionResponse:
    response = await replay_manager.pause(replay_id)
    await _action_audit(db, request, actor, replay_id, "REPLAY_PAUSED")
    return response


@router.post("/{replay_id}/seek", response_model=ReplaySessionResponse, summary="Seek replay by event time")
async def seek(replay_id: str, payload: ReplaySeek, request: Request, db: DbSession, actor: ReplayOperator) -> ReplaySessionResponse:
    response, _ = await replay_manager.seek(replay_id, payload.event_time)
    await _action_audit(db, request, actor, replay_id, "REPLAY_SEEKED", {"eventTime": payload.event_time.isoformat()})
    return response


@router.post("/{replay_id}/stop", response_model=ReplaySessionResponse, summary="Stop replay")
async def stop(replay_id: str, request: Request, db: DbSession, actor: ReplayOperator) -> ReplaySessionResponse:
    response = await replay_manager.stop(replay_id)
    await _action_audit(db, request, actor, replay_id, "REPLAY_STOPPED")
    return response


@router.post("/{replay_id}/speed", response_model=ReplaySessionResponse, summary="Change replay speed")
async def change_speed(replay_id: str, payload: ReplaySpeed, request: Request, db: DbSession, actor: ReplayOperator) -> ReplaySessionResponse:
    response = await replay_manager.set_speed(replay_id, float(payload.speed))
    await _action_audit(db, request, actor, replay_id, "REPLAY_SPEED_CHANGED", {"speed": payload.speed})
    return response


@router.get("/incidents/{incident_id}", summary="Retrieve event-time ordered source data for replay")
async def replay_incident(incident_id: str, db: DbSession, start_time: datetime | None = None, end_time: datetime | None = None) -> dict:
    incident = await get_incident(db, incident_id)
    events = [event for event in incident.events if (start_time is None or event.event_time >= start_time) and (end_time is None or event.event_time <= end_time)]
    return {"incident": incident.model_dump(by_alias=True, exclude={"events"}), "events": [event.model_dump(by_alias=True) for event in events]}
