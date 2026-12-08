import pytest

from multi_provider_api.providers import (
    GenerationRequest,
    GenerationResponse,
    ModelInfo,
    ProviderAlreadyRegisteredError,
    ProviderHealth,
    ProviderNotFoundError,
    ProviderRegistry,
    StreamChunk,
)


class FakeProvider:
    """A lightweight provider used only for registry tests."""

    name = "ollama"

    async def generate(
        self,
        request: GenerationRequest,
    ) -> GenerationResponse:
        raise NotImplementedError

    async def stream(self, request: GenerationRequest):
        yield StreamChunk(content="")

    async def health_check(self) -> ProviderHealth:
        return ProviderHealth(
            provider=self.name,
            available=True,
        )

    async def list_models(self) -> list[ModelInfo]:
        return []


def test_register_and_get_provider() -> None:
    registry = ProviderRegistry()
    provider = FakeProvider()

    registry.register(provider)

    assert registry.get("ollama") is provider


def test_provider_names_are_case_insensitive() -> None:
    registry = ProviderRegistry()
    provider = FakeProvider()

    registry.register(provider)

    assert registry.get("OLLAMA") is provider


def test_list_providers() -> None:
    registry = ProviderRegistry()
    registry.register(FakeProvider())

    assert registry.list_providers() == ["ollama"]


def test_has_provider() -> None:
    registry = ProviderRegistry()
    registry.register(FakeProvider())

    assert registry.has_provider("ollama") is True
    assert registry.has_provider("gemini") is False


def test_duplicate_provider_registration() -> None:
    registry = ProviderRegistry()

    registry.register(FakeProvider())

    with pytest.raises(ProviderAlreadyRegisteredError):
        registry.register(FakeProvider())


def test_get_unregistered_provider() -> None:
    registry = ProviderRegistry()

    with pytest.raises(ProviderNotFoundError):
        registry.get("gemini")
