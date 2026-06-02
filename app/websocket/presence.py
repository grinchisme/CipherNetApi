from fastapi import WebSocket


active_connections: dict[int, WebSocket] = {}


def is_user_online(user_id: int) -> bool:
    return user_id in active_connections
