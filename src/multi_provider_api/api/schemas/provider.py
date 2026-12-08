from pydantic import BaseModel


class ProviderInfo(BaseModel):
    name: str


class ModelResponse(BaseModel):
    provider: str
    models: list[str]


class ProviderHealthResponse(BaseModel):
    provider: str
    available: bool
    message: str | None = None
