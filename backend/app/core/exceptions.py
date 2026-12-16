"""
Application exception classes and handlers.

This module provides a standardized error handling system for the Estate Manager
application. All errors are returned in a consistent envelope format:

{
    "success": false,
    "data": null,
    "message": "Error description",
    "errors": [{"code": "ERROR_CODE", "message": "Error description"}]
}

This format makes it easy for clients to handle errors consistently.
"""

import uuid
from typing import Any

import structlog
from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

_logger = structlog.get_logger()


class AppException(Exception):  # noqa: N818
    """
    Application exception with error code and status.

    Used for business logic errors that need to return a standardized
    error response to the client. This is the base exception for
    all custom application errors.

    Attributes:
        message: Human-readable error message
        code: Machine-readable error code for client handling
        status: HTTP status code (default 400 Bad Request)
    """

    def __init__(
        self,
        message: str,
        code: str,
        status: int = status.HTTP_400_BAD_REQUEST,
    ):
        """
        Initialize the application exception.

        Args:
            message: Human-readable error message
            code: Machine-readable error code (e.g., "VALIDATION_ERROR")
            status: HTTP status code, defaults to 400 Bad Request
        """
        self.message = message
        self.code = code
        self.status = status
        super().__init__(self.message)


class ErrorResponse(BaseModel):
    """
    Error response model for the envelope.

    Represents a single error in the errors array of the response.

    Attributes:
        code: Machine-readable error code
        message: Human-readable error message
    """

    code: str
    message: str


class ResponseEnvelope(BaseModel):
    """
    Standardized response envelope for all API responses.

    All API responses follow this format to ensure consistency:
    {
        "success": bool,
        "data": Any | None,
        "message": str,
        "errors": list[ErrorResponse] | None
    }

    This envelope provides:
    - success: Boolean indicating if the request was successful
    - data: The response data (null for errors)
    - message: Human-readable message
    - errors: Array of error objects (null for success)

    Using a consistent format makes it easier for clients to handle
    both success and error responses uniformly.
    """

    success: bool
    data: Any = None
    message: str = ""
    errors: list[ErrorResponse] | None = None

    model_config = ConfigDict(protected_namespaces=())


def register_exception_handlers(app) -> None:
    """
    Register exception handlers with the FastAPI app.

    This function registers handlers for:
    1. AppException - Custom application errors
    2. HTTPException - Standard HTTP errors
    3. Exception - Catch-all for unexpected errors

    All handlers return responses in the standardized envelope format.

    This should be called during app initialization, after the app
    is created but before it starts serving requests.

    Args:
        app: FastAPI application instance
    """

    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        """
        Handle AppException with standardized envelope.

        Converts the application exception to a JSON response
        following the standard envelope format.

        Args:
            request: The incoming HTTP request
            exc: The AppException that was raised

        Returns:
            JSONResponse with error details
        """
        return JSONResponse(
            status_code=exc.status,
            content=ResponseEnvelope(
                success=False,
                data=None,
                message=exc.message,
                errors=[ErrorResponse(code=exc.code, message=exc.message)],
            ).model_dump(),
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        """
        Handle HTTPException with standardized envelope.

        Converts standard HTTP exceptions to the application's
        error envelope format.

        Args:
            request: The incoming HTTP request
            exc: The HTTPException that was raised

        Returns:
            JSONResponse with error details
        """
        return JSONResponse(
            status_code=exc.status_code,
            content=ResponseEnvelope(
                success=False,
                data=None,
                message=exc.detail,
                errors=[ErrorResponse(code="HTTP_ERROR", message=exc.detail)],
            ).model_dump(),
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception):
        """
        Handle unexpected exceptions.

        Logs the full exception with a correlation ID server-side.
        Returns only the correlation ID and a generic message to the client
        so that internal paths, stack traces, and DB errors are never exposed.
        """
        error_id = str(uuid.uuid4())
        _logger.error(
            "unhandled_exception",
            error_id=error_id,
            exc_type=type(exc).__name__,
            exc_message=str(exc),
            path=request.url.path,
            method=request.method,
            exc_info=True,
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=ResponseEnvelope(
                success=False,
                data=None,
                message=f"An unexpected error occurred. Reference: {error_id}",
                errors=[ErrorResponse(code="INTERNAL_ERROR", message=f"Reference: {error_id}")],
            ).model_dump(),
        )
