import json
import asyncio
import logging
from collections.abc import AsyncIterator

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from google.genai import errors

from multi_provider_api.api.dependencies import get_provider_registry
from multi_provider_api.api.schemas.chat import (
    ChatRequest,
    ChatResponse,
)
from multi_provider_api.providers import (
    ProviderNotFoundError,
    ProviderRegistry,
)
from multi_provider_api.services.chat import (
    generate_chat,
    stream_chat,
)

logger = logging.getLogger(__name__)

router = APIRouter()


def format_sse(event: str, data: dict) -> str:
    """Format a Server-Sent Event."""
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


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

    except (httpx.HTTPError, errors.APIError) as exc:
        logger.warning(
            "Generation failed for provider '%s': %s",
            request.provider,
            exc,
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(f"Provider '{request.provider}' is currently unavailable."),
        ) from exc


@router.post("/chat/stream")
async def chat_stream(
    request: ChatRequest,
    registry: ProviderRegistry = Depends(get_provider_registry),
) -> StreamingResponse:
    # Validate the provider and request before starting the response.
    try:
        provider_name = request.provider.lower()
        provider = registry.get(provider_name)

        # Resolve model and build the request before sending SSE headers.
        from multi_provider_api.services.chat import (
            _build_generation_request,
        )

        generation_request = _build_generation_request(request)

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

    async def event_generator() -> AsyncIterator[str]:
        latest_usage = None

        try:
            async for chunk in provider.stream(generation_request):
                if chunk.content:
                    yield format_sse(
                        "token",
                        {"content": chunk.content},
                    )

                if chunk.usage is not None:
                    latest_usage = {
                        "prompt_tokens": chunk.usage.prompt_tokens,
                        "completion_tokens": chunk.usage.completion_tokens,
                        "total_tokens": chunk.usage.total_tokens,
                    }

            if latest_usage is not None:
                yield format_sse("usage", latest_usage)

            yield format_sse("done", {"status": "completed"})

        except asyncio.CancelledError:
            logger.info(
                "Streaming cancelled for provider '%s'",
                provider_name,
            )
            raise

        except (httpx.HTTPError, errors.APIError) as exc:
            logger.warning(
                "Streaming failed for provider '%s': %s",
                provider_name,
                exc,
            )

            yield format_sse(
                "error",
                {"message": (f"Provider '{provider_name}' is currently unavailable.")},
            )

        except Exception:
            logger.exception(
                "Unexpected streaming error for provider '%s'",
                provider_name,
            )

            yield format_sse(
                "error",
                {"message": "An unexpected streaming error occurred."},
            )

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/chat/stream/v2")
async def chat_stream_v2(
    request: ChatRequest,
    registry: ProviderRegistry = Depends(get_provider_registry),
) -> StreamingResponse:
    # Validate the provider and request before starting the response.
    try:
        provider_name = request.provider.lower()
        provider = registry.get(provider_name)

        # Resolve model and build the request before sending SSE headers.
        from multi_provider_api.services.chat import (
            _build_generation_request,
        )

        generation_request = _build_generation_request(request)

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

    async def event_generator() -> AsyncIterator[str]:
        try:
            async for chunk in provider.stream(generation_request):
                if chunk.content:
                    yield format_sse(
                        "token",
                        {"content": chunk.content},
                    )

                if chunk.usage is not None:
                    yield format_sse(
                        "usage",
                        {
                            "prompt_tokens": chunk.usage.prompt_tokens,
                            "completion_tokens": chunk.usage.completion_tokens,
                            "total_tokens": chunk.usage.total_tokens,
                        },
                    )

            yield format_sse("done", {"status": "completed"})

        except (httpx.HTTPError, errors.APIError) as exc:
            logger.warning(
                "Streaming failed for provider '%s': %s",
                provider_name,
                exc,
            )

            yield format_sse(
                "error",
                {"message": (f"Provider '{provider_name}' is currently unavailable.")},
            )

        except Exception:
            logger.exception(
                "Unexpected streaming error for provider '%s'",
                provider_name,
            )

            yield format_sse(
                "error",
                {"message": "An unexpected streaming error occurred."},
            )

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
