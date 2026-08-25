from fastapi import APIRouter

from app.core.dependencies import DbSession
from app.schemas.metrics import MetricsResponse
from app.services.metrics_service import get_metrics
from app.websocket.manager import connection_manager

router = APIRouter(prefix="/metrics", tags=["Metrics"])


@router.get("", response_model=MetricsResponse, summary="Get event activity metrics")
async def metrics(db: DbSession) -> MetricsResponse:
    response = await get_metrics(db)
    response.websocket["connectedClients"] = connection_manager.connection_count
    return response
