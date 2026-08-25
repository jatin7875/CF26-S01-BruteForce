from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import select

from app.core.dependencies import DbSession, require_roles
from app.models.load_test_run import LoadTestRun
from app.models.user import User
from app.schemas.load_test import LoadTestRunCreate, LoadTestRunResponse
from app.services.audit_service import record_audit

router = APIRouter(prefix="/load-tests", tags=["Load Testing"])


@router.get("", response_model=list[LoadTestRunResponse], summary="List measured k6 test runs")
async def list_runs(db: DbSession, scenario: str | None = None, limit: Annotated[int, Query(ge=1, le=200)] = 50) -> list[LoadTestRunResponse]:
    query = select(LoadTestRun)
    if scenario:
        query = query.where(LoadTestRun.scenario == scenario.upper())
    rows = await db.scalars(query.order_by(LoadTestRun.started_at.desc()).limit(limit))
    return [LoadTestRunResponse.model_validate(row) for row in rows]


@router.post("/import", response_model=LoadTestRunResponse, status_code=201, summary="Store a completed k6 result")
async def import_run(payload: LoadTestRunCreate, request: Request, db: DbSession, actor: Annotated[User, Depends(require_roles("ADMIN"))]) -> LoadTestRunResponse:
    item = LoadTestRun(run_id=f"LTR-{uuid4().hex[:16].upper()}", created_by=actor.username, **payload.model_dump())
    db.add(item)
    await db.flush()
    await record_audit(db, actor_username=actor.username, actor_role=actor.role, action="LOAD_TEST_IMPORTED", resource_type="load_test", resource_id=item.run_id, ip_address=request.client.host if request.client else None, request_id=getattr(request.state, "request_id", None), details={"scenario": item.scenario, "virtualUsers": item.virtual_users})
    await db.refresh(item)
    return LoadTestRunResponse.model_validate(item)
