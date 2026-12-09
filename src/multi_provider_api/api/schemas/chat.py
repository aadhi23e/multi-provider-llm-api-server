from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"] = Field(
        description="The role of the message sender.",
        examples=["user"],
    )
    content: str = Field(
        min_length=1,
        description="The text content of the message.",
        examples=["Explain APIs briefly."],
    )


class ChatRequest(BaseModel):
    provider: str = Field(
        min_length=1,
        description="The provider to use, such as gemini or ollama.",
        examples=["gemini"],
    )
    model: str | None = Field(
        default=None,
        description="The model identifier. Uses the configured provider default when omitted.",
        examples=["gemini-3.5-flash"],
    )
    messages: list[ChatMessage] = Field(
        min_length=1,
        description="Conversation messages supplied to the model.",
    )
    temperature: float | None = Field(
        default=None,
        ge=0,
        le=2,
        description="Controls generation randomness. Supported range: 0 to 2.",
        examples=[0.7],
    )
    max_tokens: int | None = Field(
        default=None,
        gt=0,
        description="Maximum number of output tokens.",
        examples=[1024],
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "provider": "gemini",
                "model": "gemini-3.5-flash",
                "messages": [
                    {
                        "role": "user",
                        "content": "Explain APIs briefly.",
                    }
                ],
                "temperature": 0.7,
                "max_tokens": 1024,
            }
        }
    )


class UsageResponse(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class ChatResponse(BaseModel):
    provider: str
    model: str
    content: str
    usage: UsageResponse | None = None
