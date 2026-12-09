class AppException(Exception):
    def __init__(
        self,
        message: str,
        status_code: int,
        error_code: str,
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.error_code = error_code

        super().__init__(message)


class ProviderUnavailableError(AppException):
    def __init__(
        self,
        message: str = "The selected provider is currently unavailable.",
    ) -> None:
        super().__init__(
            message=message,
            status_code=503,
            error_code="provider_unavailable",
        )


class ProviderAuthenticationError(AppException):
    def __init__(self) -> None:
        super().__init__(
            message="The provider authentication failed. Check the provider configuration.",
            status_code=401,
            error_code="provider_authentication_failed",
        )


class ProviderPermissionError(AppException):
    def __init__(self) -> None:
        super().__init__(
            message="The provider denied permission to perform this operation.",
            status_code=403,
            error_code="provider_permission_denied",
        )


class ProviderRateLimitError(AppException):
    def __init__(self) -> None:
        super().__init__(
            message="The provider rate limit has been exceeded. Please try again later.",
            status_code=429,
            error_code="provider_rate_limited",
        )


class ProviderError(AppException):
    def __init__(self) -> None:
        super().__init__(
            message="The provider could not complete the request.",
            status_code=502,
            error_code="provider_error",
        )
