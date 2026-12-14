from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.config import Settings


class ApiError(Exception):
    def __init__(
        self,
        status: int,
        code: str,
        message: str,
        fields: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.fields = fields


def request_id(request: Request) -> str:
    value = getattr(request.state, "request_id", None)
    return value if isinstance(value, str) else "unknown"


def envelope(
    request: Request,
    code: str,
    message: str,
    fields: dict[str, str] | None = None,
) -> dict[str, Any]:
    body: dict[str, Any] = {
        "code": code,
        "message": message,
        "request_id": request_id(request),
    }
    if fields:
        body["fields"] = fields
    return {"error": body}


def error_response(
    request: Request,
    status: int,
    code: str,
    message: str,
    fields: dict[str, str] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content=envelope(request, code, message, fields),
    )


def _field_message(field: str, error_type: str, settings: Settings) -> str:
    if field == "email":
        if error_type in {"missing", "string_too_short"}:
            return "Email requis."
        return "Format d’email invalide."
    if field == "display_name":
        return "Indiquez au moins 2 caractères."
    if field == "password":
        if error_type == "missing":
            return "Mot de passe requis."
        if error_type == "string_too_short":
            return (
                f"Le mot de passe doit contenir au moins "
                f"{settings.password_min_length} caractères."
            )
        return (
            f"Le mot de passe ne doit pas dépasser "
            f"{settings.password_max_length} caractères."
        )
    return "Champ invalide."


def validation_fields(
    exc: RequestValidationError, settings: Settings
) -> dict[str, str]:
    fields: dict[str, str] = {}
    for error in exc.errors():
        location = [str(part) for part in error.get("loc", ()) if part != "body"]
        field = location[-1] if location else "body"
        fields.setdefault(
            field,
            _field_message(field, str(error.get("type", "")), settings),
        )
    return fields


def install_exception_handlers(app: Any, settings: Settings) -> None:
    @app.exception_handler(ApiError)
    async def handle_api_error(request: Request, exc: ApiError) -> JSONResponse:
        return error_response(request, exc.status, exc.code, exc.message, exc.fields)

    @app.exception_handler(RequestValidationError)
    async def handle_validation(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return error_response(
            request,
            422,
            "VALIDATION_ERROR",
            "Vérifiez les champs du formulaire.",
            validation_fields(exc, settings),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
        request.app.state.logger.exception(
            "unhandled error request_id=%s", request_id(request)
        )
        return error_response(
            request,
            500,
            "INTERNAL_ERROR",
            "Une erreur interne est survenue.",
        )
