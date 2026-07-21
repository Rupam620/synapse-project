class AppException(Exception):
    status_code = 400
    code = "bad_request"

    def __init__(self, message: str, details=None):
        super().__init__(message)
        self.message = message
        self.details = details


class ValidationException(AppException):
    status_code = 400
    code = "validation_error"


class ConflictException(AppException):
    status_code = 409
    code = "conflict"


class NotFoundException(AppException):
    status_code = 404
    code = "not_found"


class UnauthorizedException(AppException):
    status_code = 401
    code = "unauthorized"


class ForbiddenException(AppException):
    status_code = 403
    code = "forbidden"
