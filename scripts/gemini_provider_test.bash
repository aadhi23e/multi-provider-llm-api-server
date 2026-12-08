uv run python - <<'PY'
import asyncio

from google import genai

from multi_provider_api.config import get_settings
from multi_provider_api.providers import (
    GenerationRequest,
    GeminiProvider,
    ProviderMessage,
)


async def main():
    settings = get_settings()

    if not settings.gemini_api_key:
        raise ValueError("GEMINI_API_KEY is missing from .env")

    if settings.gemini_default_model == "replace-with-supported-model":
        raise ValueError("Set GEMINI_DEFAULT_MODEL in .env first")

    client = genai.Client(api_key=settings.gemini_api_key)
    provider = GeminiProvider(client)

    try:
        health = await provider.health_check()
        print("Health:", health)

        if not health.available:
            return

        models = await provider.list_models()
        print("\nAvailable models:")
        for model in models[:20]:
            print("-", model.name)

        request = GenerationRequest(
            model=settings.gemini_default_model,
            messages=[
                ProviderMessage(
                    role="user",
                    content="Explain what an API is in one sentence.",
                )
            ],
        )

        result = await provider.generate(request)

        print("\nGenerated response:")
        print(result.content)
        print("Token usage:", result.usage)

        print("\nStreaming response:")
        async for chunk in provider.stream(request):
            print(chunk.content, end="", flush=True)

        print()

    finally:
        await client.aio.aclose()
        client.close()


asyncio.run(main())
PY