from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.schemas.message import MessageRead
from app.schemas.user import UserSearchResult


class ChatCreate(BaseModel):
    participant_id: int = Field(gt=0)


class GroupChatCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    participant_ids: list[int] = Field(default_factory=list)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        clean_value = value.strip()
        if not clean_value:
            raise ValueError("Group title cannot be empty")
        return clean_value


class ChatRead(BaseModel):
    id: int
    is_group: bool
    title: str | None
    created_at: datetime
    participants: list[UserSearchResult]


class ChatListItem(BaseModel):
    id: int
    is_group: bool
    title: str | None
    created_at: datetime
    participants: list[UserSearchResult]
    last_message: MessageRead | None = None


class MessageListResponse(BaseModel):
    items: list[MessageRead]
    limit: int
    offset: int
