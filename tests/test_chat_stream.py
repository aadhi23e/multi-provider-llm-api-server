import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient

from multi_provider_api.api.dependencies import get_provider_registry
from multi_provider_api.api.routes.chat import router
from multi_provider_api.providers import (
    ProviderRegistry,
    StreamChunk,
    TokenUsage,
)
from multi_provider_api.api.exception_handlers import app_exception_handler
from multi_provider_api.exceptions import AppException


class FakeStreamingProvider:
    name = "gemini"

    def __init__(self, should_fail: bool = False) -> None:
        self.should_fail = should_fail

    async def stream(self, request):
        if self.should_fail:
            raise httpx.ConnectError("Connection refused")

        yield StreamChunk(content="Hello")
        yield StreamChunk(
            content=" world",
            usage=TokenUsage(
                prompt_tokens=10,
                completion_tokens=5,
                total_tokens=15,
            ),
        )


def create_test_client(provider: FakeStreamingProvider) -> TestClient:
    registry = ProviderRegistry()
    registry.register(provider)

    app = FastAPI()
    app.add_exception_handler(
        AppException,
        app_exception_handler,
    )
    app.include_router(router)
    app.dependency_overrides[get_provider_registry] = lambda: registry

    return TestClient(app)


def test_chat_stream_returns_sse_events():
    client = create_test_client(FakeStreamingProvider())

    response = client.post(
        "/chat/stream",
        json={
            "provider": "gemini",
            "model": "test-model",
            "messages": [
                {
                    "role": "user",
                    "content": "Say hello.",
                }
            ],
        },
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")

    body = response.text

    assert 'event: token\ndata: {"content": "Hello"}' in body
    assert 'event: token\ndata: {"content": " world"}' in body
    assert '"prompt_tokens": 10' in body
    assert 'event: done\ndata: {"status": "completed"}' in body

    assert body.count("event: usage") == 1


def test_chat_stream_returns_error_event():
    client = create_test_client(FakeStreamingProvider(should_fail=True))

    response = client.post(
        "/chat/stream",
        json={
            "provider": "gemini",
            "model": "test-model",
            "messages": [
                {
                    "role": "user",
                    "content": "Say hello.",
                }
            ],
        },
    )

    assert response.status_code == 200
    assert "event: error" in response.text
    assert "currently unavailable" in response.text
    assert "event: done" not in response.text


def test_chat_stream_unknown_provider_returns_404():
    registry = ProviderRegistry()

    app = FastAPI()
    app.add_exception_handler(
        AppException,
        app_exception_handler,
    )
    app.include_router(router)
    app.dependency_overrides[get_provider_registry] = lambda: registry

    client = TestClient(app)

    response = client.post(
        "/chat/stream",
        json={
            "provider": "unknown",
            "model": "test-model",
            "messages": [
                {
                    "role": "user",
                    "content": "Say hello.",
                }
            ],
        },
    )

    assert response.status_code == 404
    assert response.json()["error"] == "provider_not_found"
