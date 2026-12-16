"""One error format for the whole API: {"error": {"code": ..., "message": ...}}."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)

DEFAULT_CODES = {
    401: "not_authenticated",
    404: "not_found",
    405: "method_not_allowed",
}


class ApiError(Exception):
    def __init__(self, status_code: int, code: str, message: str, fields: list[dict] | None = None):
        self.status_code = status_code
        self.code = code
        self.message = message
        self.fields = fields


def invalid_field(field: str, message: str) -> ApiError:
    """A 422 for a rule Pydantic can't check alone, in the same shape as its own errors."""
    fields = [{"field": field, "message": message}]
    return ApiError(422, "validation_error", "Some fields are not valid.", fields)


def error_response(status_code: int, code: str, message: str, **extra) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message, **extra}},
    )


async def handle_api_error(_request: Request, exc: ApiError) -> JSONResponse:
    extra = {"fields": exc.fields} if exc.fields else {}
    return error_response(exc.status_code, exc.code, exc.message, **extra)


async def handle_http_exception(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
    code = DEFAULT_CODES.get(exc.status_code, "http_error")
    message = exc.detail if isinstance(exc.detail, str) else "Request failed."
    return error_response(exc.status_code, code, message)


def friendly_message(error: dict) -> str:
    """Pydantic's messages are written for developers; these are for the people filling the form."""
    kind = error["type"]
    ctx = error.get("ctx", {})
    if kind == "missing" or (kind == "string_too_short" and ctx.get("min_length") == 1):
        return "This field is required."
    if kind == "string_too_short":
        return f"Use at least {ctx['min_length']} characters."
    if kind == "string_too_long":
        return f"Use at most {ctx['max_length']} characters."
    if kind.startswith("date_"):
        return "Enter a valid date."
    if kind in ("int_type", "int_parsing", "int_from_float"):
        return "Enter a whole number."
    if kind == "greater_than_equal":
        return f"Must be at least {ctx['ge']}."
    if kind == "less_than_equal":
        return f"Must be at most {ctx['le']}."
    if kind == "literal_error":
        return f"Choose one of: {ctx['expected']}."
    return error["msg"]


async def handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
    fields = []
    for error in exc.errors():
        location = [str(part) for part in error["loc"] if part != "body"]
        fields.append({"field": ".".join(location), "message": friendly_message(error)})
    return error_response(422, "validation_error", "Some fields are not valid.", fields=fields)


async def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error", exc_info=exc)
    return error_response(500, "internal_error", "Something went wrong on our side.")


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ApiError, handle_api_error)
    app.add_exception_handler(StarletteHTTPException, handle_http_exception)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_exception_handler(Exception, handle_unexpected_error)
