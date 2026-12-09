import logging

from fastapi import Request
from fastapi.responses import JSONResponse

from multi_provider_api.api.schemas.errors import ErrorResponse
from multi_provider_api.exceptions import AppException

logger = logging.getLogger(__name__)


async def app_exception_handler(
    request: Request,
    exc: AppException,
) -> JSONResponse:
    logger.warning(
        "Application error: %s | Path: %s",
        exc.error_code,
        request.url.path,
    )

    response = ErrorResponse(
        error=exc.error_code,
        message=exc.message,
    )

    return JSONResponse(
        status_code=exc.status_code,
        content=response.model_dump(),
    )
