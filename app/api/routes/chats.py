from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_ws_manager
from app.db.database import get_db_session
from app.models.user import User
from app.schemas.chat import ChatCreate, ChatListItem, ChatRead, GroupChatCreate, MessageListResponse
from app.schemas.message import MessageCreate, MessageRead
from app.services.chat import ChatService
from app.services.message import MessageService
from app.websocket.manager import WebSocketManager

router = APIRouter()


@router.get("", response_model=list[ChatListItem])
async def list_chats(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[ChatListItem]:
    service = ChatService(session)
    return await service.list_user_chats(current_user.id)


@router.post("", response_model=ChatRead, status_code=status.HTTP_201_CREATED)
async def create_chat(
    payload: ChatCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> ChatRead:
    service = ChatService(session)
    return await service.create_private_chat(current_user_id=current_user.id, other_user_id=payload.participant_id)


@router.post("/group", response_model=ChatRead, status_code=status.HTTP_201_CREATED)
async def create_group_chat(
    payload: GroupChatCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> ChatRead:
    service = ChatService(session)
    return await service.create_group_chat(
        current_user_id=current_user.id,
        title=payload.title,
        participant_ids=payload.participant_ids,
    )


@router.delete("/{chat_id}")
async def delete_chat(
    chat_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> dict[str, str]:
    service = ChatService(session)
    await service.delete_chat(chat_id=chat_id, user_id=current_user.id)
    return {"status": "ok"}


@router.get("/{chat_id}/messages", response_model=MessageListResponse)
async def get_messages(
    chat_id: int,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> MessageListResponse:
    service = MessageService(session)
    messages = await service.list_messages(chat_id=chat_id, user_id=current_user.id, limit=limit, offset=offset)
    return MessageListResponse(items=messages, limit=limit, offset=offset)


@router.post("/{chat_id}/messages", response_model=MessageRead, status_code=status.HTTP_201_CREATED)
async def send_message(
    chat_id: int,
    payload: MessageCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    ws_manager: WebSocketManager = Depends(get_ws_manager),
) -> MessageRead:
    service = MessageService(session, ws_manager=ws_manager)
    return await service.send_message(chat_id=chat_id, sender_id=current_user.id, payload=payload)
