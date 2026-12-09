from types import SimpleNamespace

import pytest

from multi_provider_api.providers import (
    GenerationRequest,
    GeminiProvider,
    ProviderMessage,
)

from google.genai import errors

from multi_provider_api.exceptions import (
    ProviderAuthenticationError,
    ProviderError,
    ProviderPermissionError,
    ProviderRateLimitError,
    ProviderUnavailableError,
)


def make_request() -> GenerationRequest:
    return GenerationRequest(
        model="test-gemini-model",
        messages=[
            ProviderMessage(
                role="system",
                content="You are a helpful assistant.",
            ),
            ProviderMessage(
                role="user",
                content="Explain APIs briefly.",
            ),
        ],
        temperature=0.7,
        max_tokens=100,
    )


def make_usage(prompt: int, completion: int) -> object:
    return SimpleNamespace(
        prompt_token_count=prompt,
        candidates_token_count=completion,
    )


class FakePager:
    async def __aiter__(self):
        for name in [
            "models/test-gemini-model",
            "models/another-test-model",
        ]:
            yield SimpleNamespace(name=name)


class FakeModels:
    async def generate_content(self, **kwargs):
        self.generate_kwargs = kwargs

        return SimpleNamespace(
            text="An API allows software systems to communicate.",
            usage_metadata=make_usage(10, 8),
        )

    async def generate_content_stream(self, **kwargs):
        self.stream_kwargs = kwargs

        async def chunks():
            yield SimpleNamespace(
                text="An API ",
                usage_metadata=None,
            )
            yield SimpleNamespace(
                text="connects systems.",
                usage_metadata=make_usage(10, 5),
            )

        return chunks()

    async def list(self, **kwargs):
        self.list_kwargs = kwargs
        return FakePager()


def make_provider() -> tuple[GeminiProvider, FakeModels]:
    models = FakeModels()
    client = SimpleNamespace(aio=SimpleNamespace(models=models))

    return GeminiProvider(client), models


@pytest.mark.asyncio
async def test_generate() -> None:
    provider, models = make_provider()

    result = await provider.generate(make_request())

    assert result.provider == "gemini"
    assert result.model == "test-gemini-model"
    assert result.content == ("An API allows software systems to communicate.")
    assert result.usage is not None
    assert result.usage.total_tokens == 18

    config = models.generate_kwargs["config"]
    assert config.system_instruction == "You are a helpful assistant."


@pytest.mark.asyncio
async def test_stream() -> None:
    provider, _ = make_provider()

    chunks = [chunk async for chunk in provider.stream(make_request())]

    assert "".join(chunk.content for chunk in chunks) == ("An API connects systems.")

    assert chunks[-1].usage is not None
    assert chunks[-1].usage.total_tokens == 15


@pytest.mark.asyncio
async def test_list_models() -> None:
    provider, _ = make_provider()

    models = await provider.list_models()

    assert [model.name for model in models] == [
        "test-gemini-model",
        "another-test-model",
    ]

    assert all(model.provider == "gemini" for model in models)


@pytest.mark.asyncio
async def test_health_check_available() -> None:
    provider, _ = make_provider()

    result = await provider.health_check()

    assert result.provider == "gemini"
    assert result.available is True


@pytest.mark.asyncio
async def test_health_check_unavailable() -> None:
    class UnavailableModels:
        async def list(self, **kwargs):
            raise RuntimeError("API unavailable")

    client = SimpleNamespace(aio=SimpleNamespace(models=UnavailableModels()))

    provider = GeminiProvider(client)

    result = await provider.health_check()

    assert result.provider == "gemini"
    assert result.available is False
    assert "API unavailable" in result.message


def make_api_error(status_code: int) -> errors.APIError:
    return errors.APIError(
        code=status_code,
        response_json={
            "error": {
                "message": "Sensitive provider details",
            }
        },
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status_code", "expected_exception"),
    [
        (401, ProviderAuthenticationError),
        (403, ProviderPermissionError),
        (429, ProviderRateLimitError),
        (500, ProviderUnavailableError),
        (503, ProviderUnavailableError),
        (400, ProviderError),
    ],
)
async def test_generate_maps_gemini_api_errors(
    status_code: int,
    expected_exception: type[Exception],
) -> None:
    provider, models = make_provider()

    async def fail_generate(**kwargs):
        raise make_api_error(status_code)

    models.generate_content = fail_generate

    with pytest.raises(expected_exception):
        await provider.generate(make_request())


@pytest.mark.asyncio
async def test_stream_maps_gemini_api_errors() -> None:
    provider, models = make_provider()

    async def fail_stream(**kwargs):
        raise make_api_error(429)

    models.generate_content_stream = fail_stream

    with pytest.raises(ProviderRateLimitError):
        _ = [chunk async for chunk in provider.stream(make_request())]
