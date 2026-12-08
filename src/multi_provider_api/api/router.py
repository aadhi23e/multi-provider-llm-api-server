from fastapi import APIRouter

from multi_provider_api.api.routes import health

api_router = APIRouter()

api_router.include_router(
    health.router,
    tags=["Health"],
)
