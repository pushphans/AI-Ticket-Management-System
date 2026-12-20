from fastapi import APIRouter

from app.api.v1 import (
    ai,
    auth,
    categories,
    comments,
    dashboard,
    notifications,
    tickets,
    users,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(dashboard.router)
api_router.include_router(ai.router)
api_router.include_router(users.router)
api_router.include_router(categories.router)
api_router.include_router(tickets.router)
api_router.include_router(comments.router)
api_router.include_router(notifications.router)
