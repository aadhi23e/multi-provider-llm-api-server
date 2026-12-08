from fastapi import APIRouter, Depends, HTTPException, status

from multi_provider_api.api.dependencies import get_provider_registry
from multi_provider_api.api.schemas.chat import (
    ChatRequest,
    ChatResponse,
)
from multi_provider_api.providers import (
    ProviderNotFoundError,
    ProviderRegistry,
)
from multi_provider_api.services.chat import generate_chat

router = APIRouter()


@router.post(
    "/chat",
    response_model=ChatResponse,
)
async def chat(
    request: ChatRequest,
    registry: ProviderRegistry = Depends(get_provider_registry),
) -> ChatResponse:
    try:
        return await generate_chat(registry, request)

    except ProviderNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
