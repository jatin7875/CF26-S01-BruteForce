import asyncio
import logging

from fastapi import WebSocket

from app.websocket.messages import WebSocketMessage

logger = logging.getLogger("citypulse.websocket")


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()
        self._lock = asyncio.Lock()

    @property
    def connection_count(self) -> int:
        return len(self._connections)

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections.add(websocket)
        logger.info("[WEBSOCKET] client connected clients=%s", self.connection_count)

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            self._connections.discard(websocket)
        logger.info("[WEBSOCKET] client disconnected clients=%s", self.connection_count)

    async def broadcast(self, message: WebSocketMessage) -> None:
        payload = message.model_dump(mode="json", by_alias=True)
        async with self._lock:
            connections = tuple(self._connections)
        if not connections:
            return
        results = await asyncio.gather(*(connection.send_json(payload) for connection in connections), return_exceptions=True)
        dead = [connection for connection, result in zip(connections, results, strict=True) if isinstance(result, Exception)]
        if dead:
            async with self._lock:
                for connection in dead:
                    self._connections.discard(connection)
        logger.info("[WEBSOCKET] broadcast type=%s clients=%s", message.type, len(connections) - len(dead))


connection_manager = ConnectionManager()
