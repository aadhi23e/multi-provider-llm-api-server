import json
from collections.abc import AsyncIterator

import httpx

from multi_provider_api.providers.base import (
    GenerationRequest,
    GenerationResponse,
    ModelInfo,
    ProviderHealth,
    ProviderMessage,
    StreamChunk,
    TokenUsage,
)


class OllamaProvider:
    name = "ollama"

    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    @staticmethod
    def _build_payload(
        request: GenerationRequest,
        stream: bool,
    ) -> dict:
        messages = [
            {
                "role": message.role,
                "content": message.content,
            }
            for message in request.messages
        ]

        payload = {
            "model": request.model,
            "messages": messages,
            "stream": stream,
        }

        options = {}

        if request.temperature is not None:
            options["temperature"] = request.temperature

        if request.max_tokens is not None:
            options["num_predict"] = request.max_tokens

        if options:
            payload["options"] = options

        return payload

    @staticmethod
    def _extract_usage(data: dict) -> TokenUsage | None:
        prompt_tokens = data.get("prompt_eval_count")
        completion_tokens = data.get("eval_count")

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
        response = await self._client.post(
            "/api/chat",
            json=self._build_payload(request, stream=False),
        )
        response.raise_for_status()

        data = response.json()

        return GenerationResponse(
            provider=self.name,
            model=data.get("model", request.model),
            content=data.get("message", {}).get("content", ""),
            usage=self._extract_usage(data),
        )

    async def stream(
        self,
        request: GenerationRequest,
    ) -> AsyncIterator[StreamChunk]:
        async with self._client.stream(
            "POST",
            "/api/chat",
            json=self._build_payload(request, stream=True),
        ) as response:
            response.raise_for_status()

            async for line in response.aiter_lines():
                if not line:
                    continue

                data = json.loads(line)

                content = data.get("message", {}).get("content", "")
                usage = self._extract_usage(data)

                if content or usage is not None:
                    yield StreamChunk(
                        content=content,
                        usage=usage,
                    )

    async def health_check(self) -> ProviderHealth:
        try:
            response = await self._client.get("/")
            response.raise_for_status()

            return ProviderHealth(
                provider=self.name,
                available=True,
                message="Ollama is running.",
            )

        except httpx.HTTPError as exc:
            return ProviderHealth(
                provider=self.name,
                available=False,
                message=str(exc),
            )

    async def list_models(self) -> list[ModelInfo]:
        response = await self._client.get("/api/tags")
        response.raise_for_status()

        data = response.json()

        return [
            ModelInfo(
                provider=self.name,
                name=model["name"],
            )
            for model in data.get("models", [])
            if model.get("name")
        ]
