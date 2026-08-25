from fastapi import APIRouter

from app.core.dependencies import DbSession
from app.schemas.dashboard import DashboardSummary
from app.services.dashboard_service import get_summary

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummary, summary="Get the operational overview")
async def summary(db: DbSession) -> DashboardSummary:
    """Calculate database-backed incident, duplicate, service, and lag metrics; throughput remains clearly simulated in Phase 2."""
    return await get_summary(db)
