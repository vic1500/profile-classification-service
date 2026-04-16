class AppError(Exception):
    def __init__(self, status_code: int, message: str) -> None:
        self.status_code = status_code
        self.message = message
        super().__init__(message)


class UpstreamAPIError(AppError):
    def __init__(self, external_api: str) -> None:
        super().__init__(
            status_code=502,
            message=f"{external_api} returned an invalid response",
        )
