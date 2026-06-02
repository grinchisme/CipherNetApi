from datetime import datetime

from pydantic import BaseModel, ConfigDict


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    display_name: str
    is_online: bool
    last_seen: datetime | None
    created_at: datetime


class UserSearchResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    display_name: str
    is_online: bool
    last_seen: datetime | None


class UserPublicKeyRead(BaseModel):
    public_key: str | None


class PublicKeyUpdate(BaseModel):
    public_key: str
