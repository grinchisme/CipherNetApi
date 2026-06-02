from fastapi import APIRouter

from app.api.routes.auth import router as auth_router
from app.api.routes.chats import router as chats_router
from app.api.routes.me import router as me_router
from app.api.routes.uploads import router as uploads_router
from app.api.routes.users import router as users_router
from app.websocket.routes import router as websocket_router

api_router = APIRouter()
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(me_router, tags=["users"])
api_router.include_router(users_router, prefix="/users", tags=["users"])
api_router.include_router(chats_router, prefix="/chats", tags=["chats"])
api_router.include_router(uploads_router, prefix="/uploads", tags=["uploads"])
api_router.include_router(websocket_router, tags=["websocket"])
