from multi_provider_api.providers.base import LLMProvider


class ProviderNotFoundError(Exception):
    """Raised when a requested provider is not registered."""


class ProviderAlreadyRegisteredError(Exception):
    """Raised when a provider name is already registered."""


class ProviderRegistry:
    def __init__(self) -> None:
        self._providers: dict[str, LLMProvider] = {}

    def register(self, provider: LLMProvider) -> None:
        name = provider.name.lower()

        if name in self._providers:
            raise ProviderAlreadyRegisteredError(
                f"Provider '{name}' is already registered."
            )

        self._providers[name] = provider

    def get(self, name: str) -> LLMProvider:
        provider = self._providers.get(name.lower())

        if provider is None:
            raise ProviderNotFoundError(f"Provider '{name}' is not registered.")

        return provider

    def list_providers(self) -> list[str]:
        return list(self._providers.keys())

    def has_provider(self, name: str) -> bool:
        return name.lower() in self._providers
