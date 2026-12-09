import logging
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

from google.genai import errors

from multi_provider_api.exceptions import (
    ProviderAuthenticationError,
    ProviderError,
    ProviderPermissionError,
    ProviderRateLimitError,
    ProviderUnavailableError,
)

logger = logging.getLogger(__name__)


class GeminiProvider:
    name = "gemini"

    def __init__(self, client: genai.Client) -> None:
        self._client = client

    @staticmethod
    def _handle_api_error(exc: errors.APIError) -> None:
        status_code = getattr(exc, "code", None)

        logger.warning(
            "Gemini API request failed: status_code=%s, error_type=%s",
            status_code,
            type(exc).__name__,
        )

        if status_code == 401:
            raise ProviderAuthenticationError() from exc

        if status_code == 403:
            raise ProviderPermissionError() from exc

        if status_code == 429:
            raise ProviderRateLimitError() from exc

        if isinstance(status_code, int) and status_code >= 500:
            raise ProviderUnavailableError() from exc

        raise ProviderError() from exc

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
            max_output_tokens=request.max_tokens,
        )

        # Gemini 3 and later support thinking configuration.
        if request.model.startswith(("gemini-3", "gemini-4")):
            config.thinking_config = types.ThinkingConfig(
                thinking_level=types.ThinkingLevel.LOW,
            )
        else:
            config.temperature = request.temperature

        return config

    @staticmethod
    def _extract_usage(data: object) -> TokenUsage | None:
        usage = getattr(data, "usage_metadata", None)

        if usage is None:
            return None

        prompt_tokens = getattr(usage, "prompt_token_count", None)
        candidate_tokens = getattr(
            usage,
            "candidates_token_count",
            None,
        )
        thoughts_tokens = (
            getattr(
                usage,
                "thoughts_token_count",
                0,
            )
            or 0
        )

        if prompt_tokens is None or candidate_tokens is None:
            return None

        completion_tokens = candidate_tokens + thoughts_tokens

        total_tokens = getattr(usage, "total_token_count", None)

        return TokenUsage(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=(
                total_tokens
                if total_tokens is not None
                else prompt_tokens + completion_tokens
            ),
        )

    async def generate(
        self,
        request: GenerationRequest,
    ) -> GenerationResponse:
        contents, system_instruction = self._build_contents(request.messages)

        try:
            response = await self._client.aio.models.generate_content(
                model=request.model,
                contents=contents,
                config=self._build_config(
                    request,
                    system_instruction,
                ),
            )
        except errors.APIError as exc:
            self._handle_api_error(exc)

        # Log optional metadata without requiring it in mocked responses.
        candidates = getattr(response, "candidates", None) or []

        finish_reason = (
            getattr(candidates[0], "finish_reason", None) if candidates else None
        )

        logger.info(
            "Gemini generation: model=%s, finish_reason=%s, usage=%s",
            request.model,
            finish_reason,
            getattr(response, "usage_metadata", None),
        )
        for index, candidate in enumerate(candidates):
            logger.info(
                "Gemini candidate %s: finish_reason=%s, finish_message=%s",
                index,
                getattr(candidate, "finish_reason", None),
                getattr(candidate, "finish_message", None),
            )

        logger.info(
            "Gemini prompt feedback: %s",
            getattr(response, "prompt_feedback", None),
        )

        response_text = getattr(response, "text", None) or ""

        logger.debug("Gemini response text: %r", response_text)

        return GenerationResponse(
            provider=self.name,
            model=request.model,
            content=response_text,
            usage=self._extract_usage(response),
        )

    async def stream(
        self,
        request: GenerationRequest,
    ) -> AsyncIterator[StreamChunk]:
        contents, system_instruction = self._build_contents(request.messages)

        try:
            stream = await self._client.aio.models.generate_content_stream(
                model=request.model,
                contents=contents,
                config=self._build_config(
                    request,
                    system_instruction,
                ),
            )

            async for response in stream:
                content = getattr(response, "text", None) or ""
                usage = self._extract_usage(response)

                if content or usage is not None:
                    yield StreamChunk(
                        content=content,
                        usage=usage,
                    )

        except errors.APIError as exc:
            self._handle_api_error(exc)

    async def health_check(self) -> ProviderHealth:
        try:
            await self.list_models()

            return ProviderHealth(
                provider=self.name,
                available=True,
                message="Gemini API is accessible.",
            )

        except Exception as exc:
            logger.warning("Gemini health check failed: %s", exc)

            return ProviderHealth(
                provider=self.name,
                available=False,
                message=str(exc),
            )

    async def list_models(self) -> list[ModelInfo]:
        try:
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

        except errors.APIError as exc:
            self._handle_api_error(exc)
