# uv run uvicorn multi_provider_api.main:app --reload
from fastapi import FastAPI

from multi_provider_api.api.router import api_router
from multi_provider_api.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "A unified API server for local and cloud "
            "LLM inference through multiple providers."
        ),
    )

    app.include_router(
        api_router,
        prefix="/api/v1",
    )

    return app


app = create_app()
