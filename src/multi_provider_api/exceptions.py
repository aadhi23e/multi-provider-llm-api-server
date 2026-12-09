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
