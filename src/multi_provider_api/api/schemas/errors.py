from pydantic import BaseModel, ConfigDict


class ErrorResponse(BaseModel):
    error: str
    message: str

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "error": "provider_unavailable",
                "message": "The selected provider is currently unavailable.",
            }
        }
    )


ERROR_RESPONSES = {
    400: {
        "model": ErrorResponse,
        "description": "The request contains invalid input.",
    },
    401: {
        "model": ErrorResponse,
        "description": "Provider authentication failed.",
    },
    403: {
        "model": ErrorResponse,
        "description": "The provider denied permission.",
    },
    404: {
        "model": ErrorResponse,
        "description": "The requested provider was not found.",
    },
    429: {
        "model": ErrorResponse,
        "description": "The provider rate limit was exceeded.",
    },
    502: {
        "model": ErrorResponse,
        "description": "The provider returned an unexpected error.",
    },
    503: {
        "model": ErrorResponse,
        "description": "The provider is currently unavailable.",
    },
}
