import logging

from fastapi import HTTPException, status
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased, selectinload

from app.models.chat import Chat, ChatParticipant
from app.models.message import Message
from app.models.user import User
from app.schemas.chat import ChatListItem, ChatRead
from app.schemas.message import MessageRead
from app.schemas.user import UserSearchResult

logger = logging.getLogger(__name__)


class ChatService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_private_chat(self, current_user_id: int, other_user_id: int) -> ChatRead:
        if current_user_id == other_user_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot create chat with yourself")

        other_user = await self.session.get(User, other_user_id)
        if other_user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Participant not found")

        existing_chat = await self._find_private_chat(current_user_id, other_user_id)
        if existing_chat is not None:
            logger.info(
                "Reusing existing private chat",
                extra={"chat_id": existing_chat.id, "user_ids": [current_user_id, other_user_id]},
            )
            return self._build_chat_read(existing_chat)

        chat = Chat(is_group=False, created_by=current_user_id)
        self.session.add(chat)
        await self.session.flush()

        self.session.add_all(
            [
                ChatParticipant(chat_id=chat.id, user_id=current_user_id, role="owner"),
                ChatParticipant(chat_id=chat.id, user_id=other_user_id, role="member"),
            ]
        )
        await self.session.commit()

        created_chat = await self._get_chat_with_relations(chat.id)
        if created_chat is None:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to create chat")

        logger.info(
            "Created new private chat",
            extra={"chat_id": created_chat.id, "user_ids": [current_user_id, other_user_id]},
        )
        return self._build_chat_read(created_chat)

    async def create_group_chat(self, current_user_id: int, title: str, participant_ids: list[int]) -> ChatRead:
        unique_participant_ids = {participant_id for participant_id in participant_ids if participant_id != current_user_id}

        if unique_participant_ids:
            result = await self.session.execute(select(User).where(User.id.in_(unique_participant_ids)))
            found_user_ids = {user.id for user in result.scalars().all()}
            missing_user_ids = unique_participant_ids - found_user_ids
            if missing_user_ids:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Participants not found: {sorted(missing_user_ids)}",
                )

        chat = Chat(
            is_group=True,
            title=title,
            created_by=current_user_id,
        )
        self.session.add(chat)
        await self.session.flush()

        participants = [ChatParticipant(chat_id=chat.id, user_id=current_user_id, role="owner")]
        participants.extend(
            ChatParticipant(chat_id=chat.id, user_id=participant_id, role="member")
            for participant_id in sorted(unique_participant_ids)
        )
        self.session.add_all(participants)
        await self.session.commit()

        created_chat = await self._get_chat_with_relations(chat.id)
        if created_chat is None:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to create group chat")

        logger.info(
            "Created new group chat",
            extra={"chat_id": created_chat.id, "owner_id": current_user_id, "participant_ids": sorted(unique_participant_ids)},
        )
        return self._build_chat_read(created_chat)

    async def delete_chat(self, chat_id: int, user_id: int) -> None:
        chat = await self.ensure_user_in_chat(chat_id=chat_id, user_id=user_id)
        await self.session.delete(chat)
        await self.session.commit()

    async def list_user_chats(self, user_id: int) -> list[ChatListItem]:
        chats = await self._get_user_chats(user_id)
        items: list[ChatListItem] = []
        for chat in chats:
            last_message = chat.messages[-1] if chat.messages else None
            items.append(
                ChatListItem(
                    id=chat.id,
                    is_group=chat.is_group,
                    title=chat.title,
                    created_at=chat.created_at,
                    participants=[
                        UserSearchResult.model_validate(participant.user)
                        for participant in chat.participants
                    ],
                    last_message=MessageRead.model_validate(last_message) if last_message else None,
                )
            )
        return items

    async def ensure_user_in_chat(self, chat_id: int, user_id: int) -> Chat:
        chat = await self._get_chat_with_relations(chat_id)
        if chat is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")

        if all(participant.user_id != user_id for participant in chat.participants):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this chat")

        return chat

    async def _find_private_chat(self, user_a_id: int, user_b_id: int) -> Chat | None:
        participant_a = aliased(ChatParticipant)
        participant_b = aliased(ChatParticipant)
        participant_count = (
            select(ChatParticipant.chat_id, func.count(ChatParticipant.user_id).label("participant_count"))
            .group_by(ChatParticipant.chat_id)
            .subquery()
        )

        stmt = (
            select(Chat.id)
            .join(participant_a, participant_a.chat_id == Chat.id)
            .join(participant_b, participant_b.chat_id == Chat.id)
            .join(participant_count, participant_count.c.chat_id == Chat.id)
            .where(Chat.is_group.is_(False))
            .where(participant_a.user_id == user_a_id)
            .where(participant_b.user_id == user_b_id)
            .where(participant_count.c.participant_count == 2)
            .limit(1)
        )
        result = await self.session.execute(stmt)
        chat_id = result.scalar_one_or_none()
        if chat_id is None:
            return None
        return await self._get_chat_with_relations(chat_id)

    async def _get_chat_with_relations(self, chat_id: int) -> Chat | None:
        result = await self.session.execute(
            select(Chat)
            .where(Chat.id == chat_id)
            .options(
                selectinload(Chat.participants).selectinload(ChatParticipant.user),
                selectinload(Chat.messages).selectinload(Message.sender),
            )
        )
        return result.scalar_one_or_none()

    async def _get_user_chats(self, user_id: int) -> list[Chat]:
        result = await self.session.execute(
            select(Chat)
            .join(ChatParticipant)
            .where(ChatParticipant.user_id == user_id)
            .options(
                selectinload(Chat.participants).selectinload(ChatParticipant.user),
                selectinload(Chat.messages).selectinload(Message.sender),
            )
            .order_by(desc(Chat.created_at))
        )
        return list(result.scalars().unique().all())

    def _build_chat_read(self, chat: Chat) -> ChatRead:
        return ChatRead(
            id=chat.id,
            is_group=chat.is_group,
            title=chat.title,
            created_at=chat.created_at,
            participants=[UserSearchResult.model_validate(participant.user) for participant in chat.participants],
        )
