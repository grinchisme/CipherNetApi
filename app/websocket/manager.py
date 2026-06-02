import asyncio
from collections import defaultdict
from typing import Any

from fastapi import WebSocket
from starlette.websockets import WebSocketDisconnect, WebSocketState

from app.websocket.presence import active_connections


class WebSocketManager:
    def __init__(self) -> None:
        self._connections: dict[int, dict[int, set[WebSocket]]] = defaultdict(lambda: defaultdict(set))
        self.active_connections = active_connections
        self._active_connection_counts: dict[int, int] = {}
        self._lock = asyncio.Lock()

    async def connect(self, chat_id: int, user_id: int, websocket: WebSocket) -> bool:
        await websocket.accept()
        async with self._lock:
            self._connections[chat_id][user_id].add(websocket)
            previous_count = self._active_connection_counts.get(user_id, 0)
            self._active_connection_counts[user_id] = previous_count + 1
            self.active_connections[user_id] = websocket
            return previous_count == 0

    async def disconnect(self, chat_id: int, user_id: int, websocket: WebSocket) -> bool:
        async with self._lock:
            user_connections = self._connections.get(chat_id, {}).get(user_id)
            if user_connections is None:
                return False

            user_connections.discard(websocket)
            if not user_connections:
                self._connections[chat_id].pop(user_id, None)
            if chat_id in self._connections and not self._connections[chat_id]:
                self._connections.pop(chat_id, None)

            current_count = self._active_connection_counts.get(user_id)
            if current_count is None:
                return False

            next_count = current_count - 1
            if next_count > 0:
                self._active_connection_counts[user_id] = next_count
                if self.active_connections.get(user_id) is websocket:
                    replacement = self._find_active_websocket(user_id)
                    if replacement is not None:
                        self.active_connections[user_id] = replacement
                return False

            self._active_connection_counts.pop(user_id, None)
            self.active_connections.pop(user_id, None)
            return True

    async def broadcast(self, chat_id: int, payload: dict[str, Any], exclude_user_id: int | None = None) -> set[int]:
        async with self._lock:
            chat_connections = self._connections.get(chat_id, {})
            recipients = [
                (user_id, list(sockets))
                for user_id, sockets in chat_connections.items()
                if exclude_user_id is None or user_id != exclude_user_id
            ]

        disconnected: list[tuple[int, WebSocket]] = []
        offline_user_ids: set[int] = set()
        for user_id, sockets in recipients:
            for websocket in sockets:
                if websocket.client_state != WebSocketState.CONNECTED:
                    disconnected.append((user_id, websocket))
                    continue

                try:
                    await websocket.send_json(payload)
                except (WebSocketDisconnect, RuntimeError, ValueError):
                    disconnected.append((user_id, websocket))

        for user_id, websocket in disconnected:
            became_offline = await self.disconnect(chat_id, user_id, websocket)
            if became_offline:
                offline_user_ids.add(user_id)

        return offline_user_ids

    async def broadcast_to_chat(self, chat_id: int, payload: dict[str, Any]) -> set[int]:
        return await self.broadcast(chat_id, payload)

    def is_user_online(self, user_id: int) -> bool:
        return user_id in self.active_connections

    def _find_active_websocket(self, user_id: int) -> WebSocket | None:
        for chat_connections in self._connections.values():
            sockets = chat_connections.get(user_id)
            if sockets:
                return next(iter(sockets))
        return None
