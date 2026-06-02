import json
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user_from_ws_token
from app.db.database import AsyncSessionLocal
from app.models.user import User
from app.services.chat import ChatService
from app.websocket.manager import WebSocketManager

router = APIRouter()
logger = logging.getLogger(__name__)


@router.websocket("/ws/chat/{chat_id}")
async def chat_websocket(websocket: WebSocket, chat_id: int) -> None:
    async with AsyncSessionLocal() as session:
        try:
            user = await get_current_user_from_ws_token(websocket, session)
            chat_service = ChatService(session)
            await chat_service.ensure_user_in_chat(chat_id=chat_id, user_id=user.id)
        except HTTPException:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return

        manager = websocket.app.state.ws_manager
        became_online = await manager.connect(chat_id=chat_id, user_id=user.id, websocket=websocket)
        if became_online:
            await manager.broadcast_to_chat(
                chat_id,
                {
                    "event": "user.online",
                    "data": {
                        "user_id": user.id,
                    },
                },
            )

        try:
            while True:
                try:
                    raw_payload = await websocket.receive_text()
                except WebSocketDisconnect:
                    raise
                except Exception:
                    logger.exception(
                        "Failed to receive websocket payload",
                        extra={"chat_id": chat_id, "user_id": user.id},
                    )
                    continue

                try:
                    payload = json.loads(raw_payload)
                except json.JSONDecodeError:
                    logger.warning(
                        "Ignoring invalid websocket JSON payload",
                        extra={"chat_id": chat_id, "user_id": user.id},
                    )
                    continue

                if not isinstance(payload, dict):
                    logger.warning(
                        "Ignoring non-object websocket payload",
                        extra={"chat_id": chat_id, "user_id": user.id},
                    )
                    continue

                if payload.get("event") == "typing":
                    await manager.broadcast(
                        chat_id,
                        {
                            "event": "typing",
                            "data": {
                                "user_id": user.id,
                                "chat_id": chat_id,
                            },
                        },
                        exclude_user_id=user.id,
                    )
        except WebSocketDisconnect:
            await _handle_disconnect(session=session, manager=manager, chat_id=chat_id, user_id=user.id, websocket=websocket)
        except Exception:
            logger.exception(
                "Unexpected websocket error",
                extra={"chat_id": chat_id, "user_id": user.id},
            )
            await _handle_disconnect(session=session, manager=manager, chat_id=chat_id, user_id=user.id, websocket=websocket)
            await websocket.close(code=status.WS_1011_INTERNAL_ERROR)


async def _handle_disconnect(
    session: AsyncSession,
    manager: WebSocketManager,
    chat_id: int,
    user_id: int,
    websocket: WebSocket,
) -> None:
    became_offline = await manager.disconnect(chat_id=chat_id, user_id=user_id, websocket=websocket)
    if not became_offline:
        return

    last_seen = datetime.now(timezone.utc)
    db_user = await session.get(User, user_id)
    if db_user is None:
        return

    db_user.last_seen = last_seen
    await session.commit()
    await manager.broadcast_to_chat(
        chat_id,
        {
            "event": "user.offline",
            "data": {
                "user_id": user_id,
                "last_seen": last_seen.isoformat(),
            },
        },
    )
