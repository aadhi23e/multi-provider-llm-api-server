import asyncio
import json
import logging
from collections.abc import AsyncIterator

import httpx
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from google.genai import errors

from multi_provider_api.api.dependencies import get_provider_registry
from multi_provider_api.api.schemas.chat import (
    ChatRequest,
    ChatResponse,
)
from multi_provider_api.exceptions import AppException, ProviderUnavailableError
from multi_provider_api.providers import (
    ProviderNotFoundError,
    ProviderRegistry,
)
from multi_provider_api.services.chat import (
    generate_chat,
    stream_chat,
)
from multi_provider_api.api.schemas.errors import ERROR_RESPONSES

logger = logging.getLogger(__name__)

router = APIRouter()


def format_sse(event: str, data: dict) -> str:
    """Format a Server-Sent Event."""
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@router.post(
    "/chat",
    response_model=ChatResponse,
    tags=["Chat"],
    summary="Generate a chat completion",
    description="""
Generate a response from the selected LLM provider.

The client selects the provider and may optionally specify
a model. If no model is supplied, the provider's configured
default model is used.

The response contains generated text and token usage when available.
    """,
    responses={
        **ERROR_RESPONSES,
        200: {
            "description": "Chat completion generated successfully.",
            "content": {
                "application/json": {
                    "example": {
                        "provider": "gemini",
                        "model": "gemini-3.5-flash",
                        "content": "An API allows software systems to communicate.",
                        "usage": {
                            "prompt_tokens": 10,
                            "completion_tokens": 20,
                            "total_tokens": 30,
                        },
                    }
                }
            },
        },
    },
)
async def chat(
    request: ChatRequest,
    registry: ProviderRegistry = Depends(get_provider_registry),
) -> ChatResponse:
    try:
        return await generate_chat(registry, request)

    except ProviderNotFoundError as exc:
        raise AppException(
            message=f"Provider '{request.provider.lower()}' was not found.",
            status_code=404,
            error_code="provider_not_found",
        ) from exc

    except ValueError as exc:
        raise AppException(
            message=str(exc),
            status_code=400,
            error_code="invalid_request",
        ) from exc

    except (httpx.HTTPError, errors.APIError) as exc:
        logger.warning(
            "Generation failed for provider '%s' (%s).",
            request.provider,
            type(exc).__name__,
        )

        raise ProviderUnavailableError() from exc


@router.post(
    "/chat/stream",
    tags=["Chat"],
    summary="Stream a chat completion",
    description="""
Generate a response using Server-Sent Events (SSE).

Events:

- `token`: A generated text fragment.
- `usage`: Token usage information, when available.
- `done`: Indicates successful completion.
- `error`: Indicates a generation failure.

Example token event:

    event: token
    data: {"content": "Hello"}

Example usage event:

    event: usage
    data: {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}

Example completion event:

    event: done
    data: {"status": "completed"}

The HTTP response uses the `text/event-stream` media type.
    """,
    response_class=StreamingResponse,
    responses={
        200: {
            "description": "SSE stream containing token, usage, done, or error events.",
            "content": {
                "text/event-stream": {
                    "schema": {
                        "type": "string",
                    },
                    "example": (
                        'event: token\\ndata: {"content": "Hello"}\\n\\n'
                        'event: done\\ndata: {"status": "completed"}\\n\\n'
                    ),
                }
            },
        },
        **ERROR_RESPONSES,
    },
)
async def chat_stream(
    request: ChatRequest,
    registry: ProviderRegistry = Depends(get_provider_registry),
) -> StreamingResponse:
    provider_name = request.provider.lower()

    try:
        provider = registry.get(provider_name)

        # Resolve and validate the generation request before
        # starting the streaming response.
        from multi_provider_api.services.chat import (
            _build_generation_request,
        )

        generation_request = _build_generation_request(request)

    except ProviderNotFoundError as exc:
        raise AppException(
            message=f"Provider '{provider_name}' was not found.",
            status_code=404,
            error_code="provider_not_found",
        ) from exc

    except ValueError as exc:
        raise AppException(
            message=str(exc),
            status_code=400,
            error_code="invalid_request",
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

            yield format_sse(
                "done",
                {"status": "completed"},
            )

        except asyncio.CancelledError:
            logger.info(
                "Streaming cancelled for provider '%s'.",
                provider_name,
            )
            raise

        except AppException as exc:
            logger.warning(
                "Streaming provider error: provider=%s, error_code=%s",
                provider_name,
                exc.error_code,
            )

            yield format_sse(
                "error",
                {
                    "error": exc.error_code,
                    "message": exc.message,
                },
            )

        except (httpx.HTTPError, errors.APIError) as exc:
            logger.warning(
                "Streaming failed for provider '%s' (%s).",
                provider_name,
                type(exc).__name__,
            )

            yield format_sse(
                "error",
                {
                    "error": "provider_unavailable",
                    "message": ("The selected provider is currently unavailable."),
                },
            )

        except Exception:
            logger.exception(
                "Unexpected streaming error for provider '%s'.",
                provider_name,
            )

            yield format_sse(
                "error",
                {
                    "error": "internal_error",
                    "message": "An unexpected streaming error occurred.",
                },
            )

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
