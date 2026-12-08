from multi_provider_api.api.schemas.chat import (
    ChatRequest,
    ChatResponse,
    UsageResponse,
)
from multi_provider_api.config import get_settings
from multi_provider_api.providers import (
    GenerationRequest,
    ProviderMessage,
    ProviderRegistry,
)


async def generate_chat(
    registry: ProviderRegistry,
    request: ChatRequest,
) -> ChatResponse:
    provider_name = request.provider.lower()
    provider = registry.get(provider_name)

    settings = get_settings()

    default_models = {
        "ollama": settings.ollama_default_model,
        "gemini": settings.gemini_default_model,
    }

    model = request.model or default_models.get(provider_name)

    if not model or model == "replace-with-supported-model":
        raise ValueError(f"No valid default model configured for '{provider_name}'.")

    generation_request = GenerationRequest(
        model=model,
        messages=[
            ProviderMessage(
                role=message.role,
                content=message.content,
            )
            for message in request.messages
        ],
        temperature=request.temperature,
        max_tokens=request.max_tokens,
    )

    result = await provider.generate(generation_request)

    usage = None

    if result.usage is not None:
        usage = UsageResponse(
            prompt_tokens=result.usage.prompt_tokens,
            completion_tokens=result.usage.completion_tokens,
            total_tokens=result.usage.total_tokens,
        )

    return ChatResponse(
        provider=result.provider,
        model=result.model,
        content=result.content,
        usage=usage,
    )
