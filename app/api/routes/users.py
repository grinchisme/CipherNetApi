from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.database import get_db_session
from app.models.user import User
from app.schemas.user import PublicKeyUpdate, UserPublicKeyRead, UserSearchResult
from app.services.auth import AuthService

router = APIRouter()


@router.get("/search", response_model=list[UserSearchResult])
async def search_users(
    q: str = Query(min_length=1, max_length=50),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[UserSearchResult]:
    service = AuthService(session)
    users = await service.search_users(query=q, exclude_user_id=current_user.id)
    return [UserSearchResult.model_validate(user) for user in users]


@router.put("/me/public-key")
async def update_my_public_key(
    payload: PublicKeyUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> dict[str, str]:
    current_user.public_key = payload.public_key
    await session.commit()
    return {"status": "ok"}


@router.get("/{user_id}/public-key", response_model=UserPublicKeyRead)
async def get_user_public_key(
    user_id: int,
    _current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> UserPublicKeyRead:
    service = AuthService(session)
    public_key = await service.get_public_key(user_id)
    return UserPublicKeyRead(public_key=public_key)
