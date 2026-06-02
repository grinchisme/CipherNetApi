from datetime import timedelta

from fastapi import HTTPException, status
from jose import JWTError
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import create_token, decode_token, hash_password, verify_password
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenPair


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def register(self, payload: RegisterRequest) -> tuple[User, TokenPair]:
        existing = await self.session.execute(select(User).where(User.username == payload.username))
        if existing.scalar_one_or_none():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User already exists")

        user = User(
            username=payload.username,
            display_name=payload.display_name,
            password_hash=hash_password(payload.password),
            public_key=payload.public_key,
        )
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user, self._build_token_pair(user.id)

    async def get_public_key(self, user_id: int) -> str | None:
        user = await self.session.get(User, user_id)
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        return user.public_key

    async def login(self, payload: LoginRequest) -> tuple[User, TokenPair]:
        result = await self.session.execute(select(User).where(User.username == payload.username))
        user = result.scalar_one_or_none()
        if user is None or not verify_password(payload.password, user.password_hash):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")

        return user, self._build_token_pair(user.id)

    async def refresh_tokens(self, refresh_token: str) -> TokenPair:
        try:
            payload = decode_token(refresh_token)
        except JWTError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token") from exc

        if payload.get("type") != "refresh":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")

        subject = payload.get("sub")
        if subject is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")

        result = await self.session.execute(select(User).where(User.id == int(subject)))
        user = result.scalar_one_or_none()
        if user is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

        return self._build_token_pair(user.id)

    async def search_users(self, query: str, exclude_user_id: int) -> list[User]:
        pattern = f"%{query}%"
        result = await self.session.execute(
            select(User)
            .where(User.id != exclude_user_id)
            .where(or_(User.username.ilike(pattern), User.display_name.ilike(pattern)))
            .order_by(User.username.asc())
            .limit(20)
        )
        return list(result.scalars().all())

    def _build_token_pair(self, user_id: int) -> TokenPair:
        access_token = create_token(
            subject=str(user_id),
            token_type="access",
            expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
        )
        refresh_token = create_token(
            subject=str(user_id),
            token_type="refresh",
            expires_delta=timedelta(days=settings.refresh_token_expire_days),
        )
        return TokenPair(access_token=access_token, refresh_token=refresh_token)
