from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.schemas.user import UserRead

Username = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9_]+$"),
]
DisplayName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
]


class RegisterRequest(BaseModel):
    username: Username
    display_name: DisplayName
    password: str = Field(min_length=6, max_length=128)
    public_key: str | None = None


class LoginRequest(BaseModel):
    username: Username
    password: str = Field(min_length=6, max_length=128)


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class AuthResponse(BaseModel):
    user: UserRead
    tokens: TokenPair


class RefreshTokenRequest(BaseModel):
    refresh_token: str
