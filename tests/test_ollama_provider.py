import json

import httpx
import pytest
import respx

from multi_provider_api.providers import (
    GenerationRequest,
    OllamaProvider,
    ProviderMessage,
)


BASE_URL = "http://ollama.test"


def make_request() -> GenerationRequest:
    return GenerationRequest(
        model="llama3.2:3b",
        messages=[
            ProviderMessage(
                role="user",
                content="Hello Ollama!",
            )
        ],
        temperature=0.7,
        max_tokens=100,
    )


@pytest.mark.asyncio
async def test_generate() -> None:
    with respx.mock(base_url=BASE_URL) as router:
        router.post("/api/chat").mock(
            return_value=httpx.Response(
                200,
                json={
                    "model": "llama3.2:3b",
                    "message": {
                        "role": "assistant",
                        "content": "Hello! How can I help?",
                    },
                    "prompt_eval_count": 10,
                    "eval_count": 8,
                },
            )
        )

        async with httpx.AsyncClient(base_url=BASE_URL) as client:
            provider = OllamaProvider(client)
            result = await provider.generate(make_request())

        assert result.provider == "ollama"
        assert result.model == "llama3.2:3b"
        assert result.content == "Hello! How can I help?"
        assert result.usage is not None
        assert result.usage.total_tokens == 18


@pytest.mark.asyncio
async def test_stream() -> None:
    stream_data = [
        {
            "message": {"content": "Hello"},
            "done": False,
        },
        {
            "message": {"content": " there!"},
            "done": False,
        },
        {
            "message": {"content": ""},
            "done": True,
            "prompt_eval_count": 5,
            "eval_count": 3,
        },
    ]

    body = "\n".join(json.dumps(item) for item in stream_data)

    with respx.mock(base_url=BASE_URL) as router:
        router.post("/api/chat").mock(
            return_value=httpx.Response(
                200,
                content=body,
                headers={"content-type": "application/x-ndjson"},
            )
        )

        async with httpx.AsyncClient(base_url=BASE_URL) as client:
            provider = OllamaProvider(client)

            chunks = [chunk async for chunk in provider.stream(make_request())]

        assert "".join(chunk.content for chunk in chunks) == "Hello there!"
        assert chunks[-1].usage is not None
        assert chunks[-1].usage.total_tokens == 8


@pytest.mark.asyncio
async def test_health_check_available() -> None:
    with respx.mock(base_url=BASE_URL) as router:
        router.get("/").mock(return_value=httpx.Response(200, text="Ollama is running"))

        async with httpx.AsyncClient(base_url=BASE_URL) as client:
            provider = OllamaProvider(client)
            result = await provider.health_check()

        assert result.provider == "ollama"
        assert result.available is True


@pytest.mark.asyncio
async def test_health_check_unavailable() -> None:
    with respx.mock(base_url=BASE_URL) as router:
        router.get("/").mock(side_effect=httpx.ConnectError("Connection refused"))

        async with httpx.AsyncClient(base_url=BASE_URL) as client:
            provider = OllamaProvider(client)
            result = await provider.health_check()

        assert result.provider == "ollama"
        assert result.available is False


@pytest.mark.asyncio
async def test_list_models() -> None:
    with respx.mock(base_url=BASE_URL) as router:
        router.get("/api/tags").mock(
            return_value=httpx.Response(
                200,
                json={
                    "models": [
                        {"name": "llama3.2:3b"},
                        {"name": "qwen2.5:3b"},
                    ]
                },
            )
        )

        async with httpx.AsyncClient(base_url=BASE_URL) as client:
            provider = OllamaProvider(client)
            models = await provider.list_models()

        assert [model.name for model in models] == [
            "llama3.2:3b",
            "qwen2.5:3b",
        ]
        assert all(model.provider == "ollama" for model in models)
