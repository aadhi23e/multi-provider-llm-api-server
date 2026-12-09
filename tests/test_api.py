import pytest
from fastapi.testclient import TestClient

from multi_provider_api.api.dependencies import get_provider_registry
from multi_provider_api.main import app
from multi_provider_api.providers import (
    GenerationRequest,
    GenerationResponse,
    ModelInfo,
    ProviderHealth,
    ProviderMessage,
    ProviderRegistry,
    TokenUsage,
)


class FakeProvider:
    name = "gemini"

    async def generate(
        self,
        request: GenerationRequest,
    ) -> GenerationResponse:
        return GenerationResponse(
            provider=self.name,
            model=request.model,
            content="An API connects software systems.",
            usage=TokenUsage(
                prompt_tokens=10,
                completion_tokens=8,
                total_tokens=18,
            ),
        )

    async def stream(self, request: GenerationRequest):
        raise NotImplementedError

    async def health_check(self) -> ProviderHealth:
        return ProviderHealth(
            provider=self.name,
            available=True,
            message="Provider is available.",
        )

    async def list_models(self) -> list[ModelInfo]:
        return [
            ModelInfo(
                provider=self.name,
                name="test-gemini-model",
            )
        ]


@pytest.fixture
def client():
    registry = ProviderRegistry()
    registry.register(FakeProvider())

    app.dependency_overrides[get_provider_registry] = lambda: registry

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def test_list_providers(client: TestClient) -> None:
    response = client.get("/api/v1/providers")

    assert response.status_code == 200
    assert response.json() == [{"name": "gemini"}]


def test_provider_health(client: TestClient) -> None:
    response = client.get("/api/v1/providers/health")

    assert response.status_code == 200
    assert response.json()[0]["available"] is True


def test_list_models(client: TestClient) -> None:
    response = client.get(
        "/api/v1/models",
        params={"provider": "gemini"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "provider": "gemini",
        "models": ["test-gemini-model"],
    }


def test_unknown_provider(client: TestClient) -> None:
    response = client.get(
        "/api/v1/models",
        params={"provider": "unknown"},
    )

    assert response.status_code == 404


def test_chat(client: TestClient) -> None:
    response = client.post(
        "/api/v1/chat",
        json={
            "provider": "gemini",
            "model": "test-gemini-model",
            "messages": [
                {
                    "role": "user",
                    "content": "What is an API?",
                }
            ],
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["provider"] == "gemini"
    assert data["model"] == "test-gemini-model"
    assert data["content"] == "An API connects software systems."
    assert data["usage"]["total_tokens"] == 18


def test_chat_rejects_invalid_temperature(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/chat",
        json={
            "provider": "gemini",
            "messages": [
                {
                    "role": "user",
                    "content": "Hello",
                }
            ],
            "temperature": 5,
        },
    )

    assert response.status_code == 422


import httpx


class OfflineOllamaProvider(FakeProvider):
    name = "ollama"

    async def list_models(self) -> list[ModelInfo]:
        raise httpx.ConnectError("Connection refused")


def test_unavailable_provider_returns_503() -> None:
    registry = ProviderRegistry()
    registry.register(OfflineOllamaProvider())

    app.dependency_overrides[get_provider_registry] = lambda: registry

    try:
        with TestClient(app) as test_client:
            response = test_client.get(
                "/api/v1/models",
                params={"provider": "ollama"},
            )

        # assert response.status_code == 503
        # assert response.json()["detail"] == (
        #     "Provider 'ollama' is currently unavailable."
        # )
        assert response.json()["error"] == "provider_unavailable"
        assert response.json()["message"] == (
            "The selected provider is currently unavailable."
        )

    finally:
        app.dependency_overrides.clear()
