from datetime import datetime
from typing import Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, model_validator

from app.schemas.user import UserSearchResult


class MessageCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    ciphertext: str | None = Field(
        default=None,
        validation_alias=AliasChoices("ciphertext", "text"),
    )
    encrypted_key: str | None = None
    iv: str | None = None
    audio_url: str | None = None
    type: Literal["text", "voice"] = "text"

    @model_validator(mode="after")
    def validate_content(self) -> "MessageCreate":
        if self.type == "text":
            if not self.ciphertext or not self.encrypted_key or not self.iv:
                raise ValueError("Encrypted text message must include ciphertext, encrypted_key, and iv")
            self.audio_url = None
            return self

        if not self.audio_url:
            raise ValueError("Voice message must include audio_url")

        self.ciphertext = None
        self.encrypted_key = None
        self.iv = None
        return self


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    chat_id: int
    sender_id: int
    ciphertext: str | None
    encrypted_key: str | None
    iv: str | None
    type: str
    audio_url: str | None
    created_at: datetime
    sender: UserSearchResult
