from fastapi import APIRouter, Depends, HTTPException, Query, status

from multi_provider_api.api.dependencies import get_provider_registry
from multi_provider_api.api.schemas.provider import (
    ModelResponse,
    ProviderHealthResponse,
    ProviderInfo,
)
from multi_provider_api.providers import (
    ProviderRegistry,
    ProviderNotFoundError,
)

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
        health = await provider.health_check()

        results.append(
            ProviderHealthResponse(
                provider=health.provider,
                available=health.available,
                message=health.message,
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

    models = await selected_provider.list_models()

    return ModelResponse(
        provider=provider.lower(),
        models=[model.name for model in models],
    )
