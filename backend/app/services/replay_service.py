import asyncio
import logging
from datetime import datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.database import SessionLocal
from app.engines.correlation_engine import classify_incident
from app.engines.severity_engine import calculate_severity
from app.models.event import Event
from app.models.incident import Incident
from app.models.incident_event import IncidentEvent
from app.models.replay_session import ReplaySession
from app.rules.routing_rules import ROUTING_RULES
from app.schemas.event import EventResponse
from app.schemas.replay import ReplayCreate, ReplaySessionResponse
from app.services.event_service import serialize_event
from app.utils.datetime import utc_now
from app.websocket.manager import connection_manager
from app.websocket.messages import WebSocketMessage

logger = logging.getLogger("citypulse.replay")


def serialize_session(item: ReplaySession) -> ReplaySessionResponse:
    return ReplaySessionResponse.model_validate(item)


async def _incident(db: AsyncSession, incident_id: str) -> Incident:
    incident = await db.scalar(select(Incident).where(Incident.incident_id == incident_id))
    if incident is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident


async def _events(db: AsyncSession, session: ReplaySession) -> list[Event]:
    return list(await db.scalars(
        select(Event)
        .join(IncidentEvent, IncidentEvent.event_id == Event.id)
        .join(Incident, Incident.id == IncidentEvent.incident_id)
        .where(
            Incident.incident_id == session.incident_id,
            Event.event_time >= session.start_time,
            Event.event_time <= session.end_time,
        )
        .order_by(Event.event_time, Event.id)
    ))


async def create_session(db: AsyncSession, payload: ReplayCreate, username: str) -> ReplaySessionResponse:
    incident = await _incident(db, payload.incident_id)
    start_time = payload.start_time or incident.first_event_time
    end_time = payload.end_time or incident.last_event_time
    probe = ReplaySession(incident_id=incident.incident_id, start_time=start_time, end_time=end_time)
    events = await _events(db, probe)
    if not events:
        from fastapi import HTTPException
        raise HTTPException(status_code=422, detail="No incident events exist in the selected replay window")
    item = ReplaySession(
        replay_id=f"RPL-{uuid4().hex[:16].upper()}",
        incident_id=incident.incident_id,
        start_time=start_time,
        end_time=end_time,
        speed=float(payload.speed),
        status="READY",
        current_index=0,
        total_events=len(events),
        current_event_time=None,
        created_by=username,
    )
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return serialize_session(item)


async def get_session(db: AsyncSession, replay_id: str) -> ReplaySession:
    item = await db.scalar(select(ReplaySession).where(ReplaySession.replay_id == replay_id))
    if item is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Replay session not found")
    return item


async def session_payload(db: AsyncSession, session: ReplaySession, events: list[Event] | None = None) -> dict:
    all_events = events if events is not None else await _events(db, session)
    shown = all_events[:session.current_index]
    score, level, contributors = calculate_severity(shown) if shown else (0, "LOW", [])
    incident_type = classify_incident({event.event_type for event in shown}) if shown else "CITY_EVENT"
    targets = list(ROUTING_RULES.get(incident_type, ()))
    current_event: EventResponse | None = serialize_event(shown[-1]) if shown else None
    return {
        "mode": "REPLAY",
        "replayId": session.replay_id,
        "session": serialize_session(session).model_dump(mode="json", by_alias=True),
        "event": current_event.model_dump(mode="json", by_alias=True) if current_event else None,
        "state": {
            "eventCount": len(shown),
            "severityScore": score,
            "severityLevel": level,
            "severityContributors": contributors,
            "incidentType": incident_type,
            "targetServices": targets,
            "currentTimestamp": session.current_event_time.isoformat() if session.current_event_time else None,
        },
    }


class ReplayManager:
    def __init__(self) -> None:
        self._tasks: dict[str, asyncio.Task] = {}

    async def play(self, replay_id: str) -> ReplaySessionResponse:
        async with SessionLocal() as db:
            session = await get_session(db, replay_id)
            if session.status == "RUNNING":
                return serialize_session(session)
            if session.status in {"COMPLETED", "CANCELLED"}:
                session.current_index = 0
                session.current_event_time = None
                session.completed_at = None
            session.status = "RUNNING"
            session.started_at = session.started_at or utc_now()
            session.paused_at = None
            await db.commit()
            await db.refresh(session)
            response = serialize_session(session)
        task = self._tasks.get(replay_id)
        if task is None or task.done():
            self._tasks[replay_id] = asyncio.create_task(self._run(replay_id), name=f"replay-{replay_id}")
        return response

    async def pause(self, replay_id: str) -> ReplaySessionResponse:
        task = self._tasks.pop(replay_id, None)
        if task and not task.done():
            task.cancel()
        async with SessionLocal() as db:
            session = await get_session(db, replay_id)
            session.status = "PAUSED"
            session.paused_at = utc_now()
            await db.commit()
            await db.refresh(session)
            return serialize_session(session)

    async def stop(self, replay_id: str) -> ReplaySessionResponse:
        task = self._tasks.pop(replay_id, None)
        if task and not task.done():
            task.cancel()
        async with SessionLocal() as db:
            session = await get_session(db, replay_id)
            session.status = "CANCELLED"
            session.completed_at = utc_now()
            await db.commit()
            await db.refresh(session)
            return serialize_session(session)

    async def seek(self, replay_id: str, event_time: datetime) -> tuple[ReplaySessionResponse, dict]:
        task = self._tasks.pop(replay_id, None)
        if task and not task.done():
            task.cancel()
        async with SessionLocal() as db:
            session = await get_session(db, replay_id)
            events = await _events(db, session)
            session.current_index = sum(event.event_time <= event_time for event in events)
            session.current_event_time = events[session.current_index - 1].event_time if session.current_index else None
            session.status = "PAUSED"
            session.paused_at = utc_now()
            await db.commit()
            await db.refresh(session)
            payload = await session_payload(db, session, events)
            response = serialize_session(session)
        await connection_manager.broadcast(WebSocketMessage(type="REPLAY_EVENT", timestamp=utc_now(), data={**payload, "action": "SEEK"}))
        return response, payload

    async def set_speed(self, replay_id: str, speed: float) -> ReplaySessionResponse:
        async with SessionLocal() as db:
            session = await get_session(db, replay_id)
            session.speed = speed
            await db.commit()
            await db.refresh(session)
            return serialize_session(session)

    async def _run(self, replay_id: str) -> None:
        try:
            async with SessionLocal() as db:
                session = await get_session(db, replay_id)
                events = await _events(db, session)
            while True:
                async with SessionLocal() as db:
                    session = await get_session(db, replay_id)
                    if session.status != "RUNNING":
                        return
                    if session.current_index >= len(events):
                        session.status = "COMPLETED"
                        session.completed_at = utc_now()
                        await db.commit()
                        await db.refresh(session)
                        payload = await session_payload(db, session, events)
                        await connection_manager.broadcast(WebSocketMessage(type="REPLAY_EVENT", timestamp=utc_now(), data={**payload, "action": "COMPLETED"}))
                        return
                    previous_time = events[session.current_index - 1].event_time if session.current_index else None
                    event = events[session.current_index]
                    session.current_index += 1
                    session.current_event_time = event.event_time
                    await db.commit()
                    await db.refresh(session)
                    payload = await session_payload(db, session, events)
                await connection_manager.broadcast(WebSocketMessage(type="REPLAY_EVENT", timestamp=utc_now(), data={**payload, "action": "EVENT"}))
                if previous_time is None:
                    delay = 0.35
                else:
                    delay = max(0.05, (event.event_time - previous_time).total_seconds() / session.speed)
                    delay = min(delay, settings.replay_max_delay_seconds)
                await asyncio.sleep(delay)
        except asyncio.CancelledError:
            return
        except Exception:
            logger.exception("[REPLAY] session failed replayId=%s", replay_id)
            async with SessionLocal() as db:
                session = await get_session(db, replay_id)
                session.status = "FAILED"
                session.completed_at = utc_now()
                await db.commit()
        finally:
            self._tasks.pop(replay_id, None)


replay_manager = ReplayManager()
