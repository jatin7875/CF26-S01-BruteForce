from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.core.dependencies import DbSession, require_roles
from app.models.user import User
from app.schemas.service import ServiceDetail, ServiceResponse, ServiceStatusUpdate
from app.schemas.delivery import DeliveryResponse
from app.services import service_health_service
from app.utils.datetime import utc_now
from app.websocket.manager import connection_manager
from app.websocket.messages import WebSocketMessage
from app.services.audit_service import record_audit

router = APIRouter(prefix="/services", tags=["Services"])


@router.get("", response_model=list[ServiceResponse], summary="List connected city services")
async def list_services(db: DbSession) -> list[ServiceResponse]:
    return await service_health_service.list_services(db)


@router.get("/{service_id}", response_model=ServiceDetail, summary="Get service health detail")
async def get_service(service_id: str, db: DbSession) -> ServiceDetail:
    return await service_health_service.get_service(db, service_id)


@router.patch("/{service_id}/status", response_model=ServiceResponse, summary="Change a simulated service state")
async def update_status(service_id: str, payload: ServiceStatusUpdate, request: Request, db: DbSession, actor: Annotated[User, Depends(require_roles("ADMIN", "OPERATOR"))]) -> ServiceResponse:
    response, recovered = await service_health_service.update_status_with_recovery(db, service_id, payload.status)
    await record_audit(db, actor_username=actor.username, actor_role=actor.role, action="SERVICE_STATUS_CHANGED", resource_type="service", resource_id=service_id, ip_address=request.client.host if request.client else None, request_id=getattr(request.state, "request_id", None), details={"newStatus": payload.status, "recoveredDeliveries": len(recovered)})
    now = utc_now()
    await connection_manager.broadcast(WebSocketMessage(type="SERVICE_STATUS_UPDATED", timestamp=now, data={"service": response.model_dump(mode="json", by_alias=True), "recoveredDeliveries": len(recovered)}))
    for delivery in recovered:
        await connection_manager.broadcast(WebSocketMessage(type="DELIVERY_STATUS_UPDATED", timestamp=now, data={"deliveryId": delivery.delivery_id, "status": delivery.status, "serviceId": service_id, "recovered": True}))
    return response


@router.get("/{service_id}/pending-deliveries", response_model=list[DeliveryResponse], summary="List retained deliveries waiting for a service")
async def get_pending_deliveries(service_id: str, db: DbSession) -> list[DeliveryResponse]:
    return await service_health_service.pending_deliveries(db, service_id)
