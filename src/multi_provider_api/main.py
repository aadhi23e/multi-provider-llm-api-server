# uv run uvicorn multi_provider_api.main:app --reload

from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

import httpx
from fastapi import FastAPI
from google import genai

from multi_provider_api.api.router import api_router
from multi_provider_api.config import get_settings
from multi_provider_api.providers import (
    GeminiProvider,
    OllamaProvider,
    ProviderRegistry,
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()

    http_client = httpx.AsyncClient(
        base_url=settings.ollama_base_url,
        timeout=settings.provider_timeout_seconds,
    )

    registry = ProviderRegistry()

    ollama_provider = OllamaProvider(http_client)
    registry.register(ollama_provider)

    gemini_client = None

    if settings.gemini_api_key:
        gemini_client = genai.Client(
            api_key=settings.gemini_api_key,
        )

        registry.register(GeminiProvider(gemini_client))

    app.state.provider_registry = registry

    try:
        yield
    finally:
        await http_client.aclose()

        if gemini_client is not None:
            await gemini_client.aio.aclose()
            gemini_client.close()


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "A unified API server for local and cloud "
            "LLM inference through multiple providers."
        ),
        lifespan=lifespan,
    )

    app.include_router(
        api_router,
        prefix="/api/v1",
    )

    return app


app = create_app()
