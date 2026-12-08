from collections.abc import AsyncIterator

from google import genai
from google.genai import types

from multi_provider_api.providers.base import (
    GenerationRequest,
    GenerationResponse,
    ModelInfo,
    ProviderHealth,
    ProviderMessage,
    StreamChunk,
    TokenUsage,
)


class GeminiProvider:
    name = "gemini"

    def __init__(self, client: genai.Client) -> None:
        self._client = client

    @staticmethod
    def _build_contents(
        messages: list[ProviderMessage],
    ) -> tuple[list[types.Content], str | None]:
        contents: list[types.Content] = []
        system_messages: list[str] = []

        for message in messages:
            if message.role == "system":
                system_messages.append(message.content)
                continue

            role = "model" if message.role == "assistant" else "user"

            contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=message.content)],
                )
            )

        system_instruction = "\n\n".join(system_messages) if system_messages else None

        return contents, system_instruction

    @staticmethod
    def _build_config(
        request: GenerationRequest,
        system_instruction: str | None,
    ) -> types.GenerateContentConfig:
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=request.temperature,
            max_output_tokens=request.max_tokens,
        )

        return config

    @staticmethod
    def _extract_usage(data: object) -> TokenUsage | None:
        usage = getattr(data, "usage_metadata", None)

        if usage is None:
            return None

        prompt_tokens = getattr(usage, "prompt_token_count", None)
        completion_tokens = getattr(
            usage,
            "candidates_token_count",
            None,
        )

        if prompt_tokens is None or completion_tokens is None:
            return None

        return TokenUsage(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
        )

    async def generate(
        self,
        request: GenerationRequest,
    ) -> GenerationResponse:
        contents, system_instruction = self._build_contents(request.messages)

        response = await self._client.aio.models.generate_content(
            model=request.model,
            contents=contents,
            config=self._build_config(
                request,
                system_instruction,
            ),
        )

        return GenerationResponse(
            provider=self.name,
            model=request.model,
            content=response.text or "",
            usage=self._extract_usage(response),
        )

    async def stream(
        self,
        request: GenerationRequest,
    ) -> AsyncIterator[StreamChunk]:
        contents, system_instruction = self._build_contents(request.messages)

        stream = await self._client.aio.models.generate_content_stream(
            model=request.model,
            contents=contents,
            config=self._build_config(
                request,
                system_instruction,
            ),
        )

        async for response in stream:
            content = response.text or ""
            usage = self._extract_usage(response)

            if content or usage is not None:
                yield StreamChunk(
                    content=content,
                    usage=usage,
                )

    async def health_check(self) -> ProviderHealth:
        try:
            await self.list_models()

            return ProviderHealth(
                provider=self.name,
                available=True,
                message="Gemini API is accessible.",
            )

        except Exception as exc:
            return ProviderHealth(
                provider=self.name,
                available=False,
                message=str(exc),
            )

    async def list_models(self) -> list[ModelInfo]:
        pager = await self._client.aio.models.list(config={"page_size": 100})

        models: list[ModelInfo] = []

        async for model in pager:
            if not model.name:
                continue

            model_name = model.name.removeprefix("models/")

            models.append(
                ModelInfo(
                    provider=self.name,
                    name=model_name,
                )
            )

        return models
