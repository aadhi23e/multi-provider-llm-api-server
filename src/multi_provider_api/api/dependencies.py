from fastapi import HTTPException, Request, status

from multi_provider_api.providers import ProviderRegistry


def get_provider_registry(request: Request) -> ProviderRegistry:
    registry = getattr(
        request.app.state,
        "provider_registry",
        None,
    )

    if registry is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Provider registry is not initialized.",
        )

    return registry
