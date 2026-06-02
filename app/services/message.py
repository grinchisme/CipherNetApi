from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.message import Message
from app.schemas.message import MessageCreate, MessageRead
from app.services.chat import ChatService
from app.websocket.manager import WebSocketManager


class MessageService:
    def __init__(self, session: AsyncSession, ws_manager: WebSocketManager | None = None) -> None:
        self.session = session
        self.chat_service = ChatService(session)
        self.ws_manager = ws_manager

    async def list_messages(self, chat_id: int, user_id: int, limit: int, offset: int) -> list[MessageRead]:
        await self.chat_service.ensure_user_in_chat(chat_id, user_id)

        result = await self.session.execute(
            select(Message)
            .where(Message.chat_id == chat_id)
            .options(selectinload(Message.sender))
            .order_by(desc(Message.created_at), desc(Message.id))
            .offset(offset)
            .limit(limit)
        )
        messages = list(result.scalars().all())
        messages.reverse()
        return [MessageRead.model_validate(message) for message in messages]

    async def send_message(self, chat_id: int, sender_id: int, payload: MessageCreate) -> MessageRead:
        await self.chat_service.ensure_user_in_chat(chat_id, sender_id)

        if payload.type == "text" and (
            not payload.ciphertext or not payload.encrypted_key or not payload.iv
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Encrypted text message must include ciphertext, encrypted_key, and iv",
            )

        if payload.type == "voice" and not payload.audio_url:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Voice message must include audio_url")

        message = Message(
            chat_id=chat_id,
            sender_id=sender_id,
            ciphertext=payload.ciphertext,
            encrypted_key=payload.encrypted_key,
            iv=payload.iv,
            type=payload.type,
            audio_url=payload.audio_url,
        )
        self.session.add(message)
        await self.session.flush()
        await self.session.commit()

        result = await self.session.execute(
            select(Message).where(Message.id == message.id).options(selectinload(Message.sender))
        )
        created_message = result.scalar_one()
        message_read = MessageRead.model_validate(created_message)

        if self.ws_manager is not None:
            # Relay encrypted payloads unchanged; decryption stays on the client.
            await self.ws_manager.broadcast(
                chat_id,
                {
                    "event": "message.created",
                    "data": message_read.model_dump(mode="json"),
                },
            )

        return message_read
