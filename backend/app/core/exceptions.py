class AppError(Exception):
    status_code = 500
    message = "Internal server error"

    def __init__(self, message: str | None = None):
        self.message = message or self.message


class AuthenticationError(AppError):
    status_code = 401
    message = "Authentication required"


class PermissionDeniedError(AppError):
    status_code = 403
    message = "Permission denied"


class ProviderDisabledError(AppError):
    status_code = 403
    message = "Provider is not available"


class NotFoundError(AppError):
    status_code = 404
    message = "Resource not found"


class ConflictError(AppError):
    status_code = 409
    message = "Conflict"


class InvalidRequestError(AppError):
    status_code = 400
    message = "Invalid request"


class QuotaExceededError(AppError):
    status_code = 429
    message = "Daily query limit reached"


class TooManyRequestsError(AppError):
    status_code = 429
    message = "Too many requests — please try again later."


class ServiceUnavailableError(AppError):
    status_code = 503
    message = "Service unavailable"


class BadGatewayError(AppError):
    status_code = 502
    message = "An upstream service failed"
