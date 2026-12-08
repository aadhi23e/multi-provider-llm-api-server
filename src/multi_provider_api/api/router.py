from fastapi import APIRouter

from multi_provider_api.api.routes import chat, health, providers

api_router = APIRouter()

api_router.include_router(
    health.router,
    tags=["Health"],
)

api_router.include_router(
    providers.router,
    tags=["Providers"],
)

api_router.include_router(
    chat.router,
    tags=["Chat"],
)
