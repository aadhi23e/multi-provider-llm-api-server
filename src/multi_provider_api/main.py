import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from google import genai

from multi_provider_api.api.exception_handlers import app_exception_handler
from multi_provider_api.api.router import api_router
from multi_provider_api.config import get_settings
from multi_provider_api.exceptions import AppException
from multi_provider_api.logging_config import configure_logging
from multi_provider_api.providers import (
    GeminiProvider,
    OllamaProvider,
    ProviderRegistry,
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging(settings.log_level)

    logger.info("Starting %s", settings.app_name)

    http_client = httpx.AsyncClient(
        base_url=settings.ollama_base_url,
        timeout=settings.provider_timeout_seconds,
    )

    registry = ProviderRegistry()

    ollama_provider = OllamaProvider(http_client)
    registry.register(ollama_provider)
    logger.info("Registered provider: ollama")

    gemini_client = None

    if settings.gemini_api_key:
        gemini_client = genai.Client(
            api_key=settings.gemini_api_key,
        )

        registry.register(GeminiProvider(gemini_client))
        logger.info("Registered provider: gemini")
    else:
        logger.warning(
            "Gemini provider was not registered because GEMINI_API_KEY is missing."
        )

    app.state.provider_registry = registry

    logger.info("Application startup completed")

    try:
        yield
    finally:
        logger.info("Shutting down application")

        await http_client.aclose()

        if gemini_client is not None:
            await gemini_client.aio.aclose()
            gemini_client.close()

        logger.info("Application shutdown completed")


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

    # Register application-wide exception handlers.
    app.add_exception_handler(
        AppException,
        app_exception_handler,
    )

    app.include_router(
        api_router,
        prefix="/api/v1",
    )

    return app


app = create_app()
