from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Literal, Protocol


MessageRole = Literal["system", "user", "assistant"]


@dataclass(frozen=True, slots=True)
class ProviderMessage:
    role: MessageRole
    content: str


@dataclass(frozen=True, slots=True)
class GenerationRequest:
    model: str
    messages: list[ProviderMessage]
    temperature: float | None = None
    max_tokens: int | None = None


@dataclass(frozen=True, slots=True)
class TokenUsage:
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


@dataclass(frozen=True, slots=True)
class GenerationResponse:
    provider: str
    model: str
    content: str
    usage: TokenUsage | None = None


@dataclass(frozen=True, slots=True)
class StreamChunk:
    content: str
    usage: TokenUsage | None = None


@dataclass(frozen=True, slots=True)
class ProviderHealth:
    provider: str
    available: bool
    message: str | None = None


@dataclass(frozen=True, slots=True)
class ModelInfo:
    provider: str
    name: str


class LLMProvider(Protocol):
    name: str

    async def generate(
        self,
        request: GenerationRequest,
    ) -> GenerationResponse: ...

    def stream(
        self,
        request: GenerationRequest,
    ) -> AsyncIterator[StreamChunk]: ...

    async def health_check(self) -> ProviderHealth: ...

    async def list_models(self) -> list[ModelInfo]: ...
