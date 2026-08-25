from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.config import settings
from app.websocket.manager import connection_manager
from app.core.security import decode_access_token
import jwt

router = APIRouter(tags=["Realtime"])


@router.websocket("/ws/events")
async def events_socket(websocket: WebSocket) -> None:
    if not settings.websocket_enabled:
        await websocket.close(code=1013, reason="WebSocket service disabled")
        return
    # Authentication is not required for the dashboard websocket connection
    await connection_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await connection_manager.disconnect(websocket)
    except Exception:
        await connection_manager.disconnect(websocket)
