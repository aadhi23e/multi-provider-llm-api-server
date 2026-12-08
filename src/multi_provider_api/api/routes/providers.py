import logging

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, status
from google.genai import errors

from multi_provider_api.api.dependencies import get_provider_registry
from multi_provider_api.api.schemas.provider import (
    ModelResponse,
    ProviderHealthResponse,
    ProviderInfo,
)
from multi_provider_api.providers import (
    ProviderNotFoundError,
    ProviderRegistry,
)

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get(
    "/providers",
    response_model=list[ProviderInfo],
)
async def list_providers(
    registry: ProviderRegistry = Depends(get_provider_registry),
) -> list[ProviderInfo]:
    return [ProviderInfo(name=name) for name in registry.list_providers()]


@router.get(
    "/providers/health",
    response_model=list[ProviderHealthResponse],
)
async def provider_health(
    registry: ProviderRegistry = Depends(get_provider_registry),
) -> list[ProviderHealthResponse]:
    results = []

    for name in registry.list_providers():
        provider = registry.get(name)

        try:
            health = await provider.health_check()

            results.append(
                ProviderHealthResponse(
                    provider=health.provider,
                    available=health.available,
                    message=health.message,
                )
            )

        except Exception:
            logger.exception(
                "Health check failed for provider '%s'.",
                name,
            )

            results.append(
                ProviderHealthResponse(
                    provider=name,
                    available=False,
                    message="Provider health check failed.",
                )
            )

    return results


@router.get(
    "/models",
    response_model=ModelResponse,
)
async def list_models(
    provider: str = Query(min_length=1),
    registry: ProviderRegistry = Depends(get_provider_registry),
) -> ModelResponse:
    try:
        selected_provider = registry.get(provider)

    except ProviderNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    try:
        models = await selected_provider.list_models()

    except (httpx.HTTPError, errors.APIError) as exc:
        logger.warning(
            "Could not retrieve models from provider '%s': %s",
            provider,
            exc,
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Provider '{provider}' is currently unavailable.",
        ) from exc

    return ModelResponse(
        provider=provider.lower(),
        models=[model.name for model in models],
    )
