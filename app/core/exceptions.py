from typing import Any


class AppError(Exception):
    status_code = 500
    code = "internal_error"

    def __init__(
        self,
        message: str,
        *,
        details: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}
        self.headers = headers or {}


class WorkflowError(AppError):
    status_code = 409
    code = "workflow_error"


class WorkflowPausedError(WorkflowError):
    code = "workflow_paused"


class ExternalServiceError(AppError):
    status_code = 502
    code = "external_service_error"


class RecordNotFoundError(AppError):
    status_code = 404
    code = "record_not_found"


class InputFileError(AppError):
    status_code = 422
    code = "input_file_error"


class AuthenticationError(AppError):
    status_code = 401
    code = "authentication_failed"

    def __init__(
        self, message: str = "Authentication failed.", *, details: dict[str, Any] | None = None
    ) -> None:
        super().__init__(
            message,
            details=details,
            headers={"WWW-Authenticate": "Bearer"},
        )


class ConflictError(AppError):
    status_code = 409
    code = "conflict"
