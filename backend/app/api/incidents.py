from typing import Annotated

from fastapi import APIRouter, Query

from app.core.dependencies import DbSession
from app.schemas.delivery import DeliveryResponse
from app.schemas.incident import IncidentDetail, IncidentPage
from app.services import incident_service

router = APIRouter(prefix="/incidents", tags=["Incidents"])


@router.get("", response_model=IncidentPage, summary="List correlated incidents")
async def list_incidents(db: DbSession, page: Annotated[int, Query(ge=1)] = 1, page_size: Annotated[int, Query(alias="pageSize", ge=1, le=200)] = 50, status: str | None = None, severity: str | None = None, location: str | None = None, search: str | None = None) -> IncidentPage:
    return await incident_service.list_incidents(db, page=page, page_size=page_size, status=status, severity=severity, location=location, search=search)


@router.get("/{incident_id}", response_model=IncidentDetail, summary="Get incident command detail")
async def get_incident(incident_id: str, db: DbSession) -> IncidentDetail:
    """Return the incident, event-time-ordered events, delivery state, and persisted severity contributors."""
    return await incident_service.get_incident(db, incident_id)


@router.get("/{incident_id}/timeline", summary="Get an event-time-ordered incident timeline")
async def get_timeline(incident_id: str, db: DbSession) -> list[dict]:
    return await incident_service.get_incident_timeline(db, incident_id)


@router.get("/{incident_id}/deliveries", response_model=list[DeliveryResponse], summary="Get incident delivery outcomes")
async def get_deliveries(incident_id: str, db: DbSession) -> list[DeliveryResponse]:
    return await incident_service.get_incident_deliveries(db, incident_id)


@router.get("/{incident_id}/severity", summary="Get the deterministic severity explanation")
async def get_severity(incident_id: str, db: DbSession) -> dict:
    return await incident_service.get_incident_severity(db, incident_id)
