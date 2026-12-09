import asyncio
import logging

import httpx
from fastapi import APIRouter, Depends, Query
from google.genai import errors

from multi_provider_api.api.dependencies import get_provider_registry
from multi_provider_api.api.schemas.provider import (
    ModelResponse,
    ProviderHealthResponse,
    ProviderInfo,
)
from multi_provider_api.exceptions import AppException, ProviderUnavailableError
from multi_provider_api.providers import ProviderRegistry

from multi_provider_api.api.schemas.errors import ERROR_RESPONSES
from multi_provider_api.providers import ProviderNotFoundError

logger = logging.getLogger(__name__)

router = APIRouter()

HEALTH_CHECK_TIMEOUT_SECONDS = 5.0


@router.get(
    "/providers",
    response_model=list[ProviderInfo],
    tags=["Providers"],
    summary="List registered providers",
    description="Returns the LLM providers registered with this application.",
)
async def list_providers(
    registry: ProviderRegistry = Depends(get_provider_registry),
) -> list[ProviderInfo]:
    return [ProviderInfo(name=name) for name in registry.list_providers()]


async def check_provider_health(
    name: str,
    registry: ProviderRegistry,
) -> ProviderHealthResponse:
    provider = registry.get(name)

    try:
        health = await asyncio.wait_for(
            provider.health_check(),
            timeout=HEALTH_CHECK_TIMEOUT_SECONDS,
        )

        if health.available:
            logger.info(
                "Provider '%s' health check successful.",
                name,
            )
        else:
            logger.warning(
                "Provider '%s' is unavailable: %s",
                name,
                health.message,
            )

        return ProviderHealthResponse(
            provider=health.provider,
            available=health.available,
            message=health.message,
        )

    except TimeoutError:
        logger.warning(
            "Health check timed out for provider '%s'.",
            name,
        )

        return ProviderHealthResponse(
            provider=name,
            available=False,
            message="Provider health check timed out.",
        )

    except Exception:
        logger.exception(
            "Unexpected health check failure for provider '%s'.",
            name,
        )

        return ProviderHealthResponse(
            provider=name,
            available=False,
            message="Provider health check failed.",
        )


@router.get(
    "/providers/health",
    response_model=list[ProviderHealthResponse],
    tags=["Providers"],
    summary="Check provider health",
    description="""
Checks the availability of all registered providers.

Each provider is checked independently with a timeout.
An unavailable provider does not prevent health information
from being returned for other providers.
    """,
)
async def provider_health(
    registry: ProviderRegistry = Depends(get_provider_registry),
) -> list[ProviderHealthResponse]:
    provider_names = registry.list_providers()

    return list(
        await asyncio.gather(
            *(check_provider_health(name, registry) for name in provider_names)
        )
    )


@router.get(
    "/models",
    response_model=ModelResponse,
    tags=["Models"],
    summary="List available models",
    description="Returns the models available through the selected provider.",
    responses=ERROR_RESPONSES,
)
async def list_models(
    provider: str = Query(min_length=1),
    registry: ProviderRegistry = Depends(get_provider_registry),
) -> ModelResponse:
    provider_name = provider.lower()

    try:
        selected_provider = registry.get(provider_name)

    except ProviderNotFoundError as exc:
        raise AppException(
            message=f"Provider '{provider_name}' was not found.",
            status_code=404,
            error_code="provider_not_found",
        ) from exc

    try:
        models = await selected_provider.list_models()

    except (httpx.HTTPError, errors.APIError) as exc:
        logger.warning(
            "Model retrieval failed for provider '%s' (%s).",
            provider_name,
            type(exc).__name__,
        )

        raise ProviderUnavailableError() from exc

    return ModelResponse(
        provider=provider_name,
        models=[model.name for model in models],
    )
