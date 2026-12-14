import hashlib
import hmac
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import Request, Response

from app.core.config import Settings
from app.core.errors import ApiError

_password_hasher = PasswordHasher()


def normalize_email(email: str) -> str:
    return email.strip().lower()


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def new_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def tokens_match(raw: str, stored_hash: str) -> bool:
    return hmac.compare_digest(hash_token(raw), stored_hash)


def set_session_cookie(
    response: Response, settings: Settings, token: str, max_age: int
) -> None:
    response.set_cookie(
        key=settings.cookie_name,
        value=token,
        max_age=max_age,
        httponly=True,
        secure=settings.secure_cookie,
        samesite="lax",
        path="/",
    )


def clear_session_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        key=settings.cookie_name,
        httponly=True,
        secure=settings.secure_cookie,
        samesite="lax",
        path="/",
    )


def set_pre_auth_cookie(response: Response, settings: Settings, token: str) -> None:
    response.set_cookie(
        key=settings.pre_auth_cookie_name,
        value=token,
        max_age=settings.pre_auth_cookie_seconds,
        httponly=True,
        secure=settings.secure_cookie,
        samesite="lax",
        path="/",
    )


def clear_pre_auth_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        key=settings.pre_auth_cookie_name,
        httponly=True,
        secure=settings.secure_cookie,
        samesite="lax",
        path="/",
    )


def verify_origin(request: Request, settings: Settings) -> None:
    origin = request.headers.get("origin")
    if origin and origin != settings.app_origin:
        raise ApiError(403, "CSRF_INVALID", "Origine de la requête refusée.")


def require_pre_auth_csrf(request: Request, settings: Settings) -> None:
    verify_origin(request, settings)
    header = request.headers.get("x-csrf-token")
    cookie = request.cookies.get(settings.pre_auth_cookie_name)
    if not header or not cookie or not hmac.compare_digest(header, cookie):
        raise ApiError(
            403,
            "CSRF_INVALID",
            "Jeton CSRF absent ou invalide.",
        )


def require_csrf(request: Request, settings: Settings, csrf_hash: str) -> None:
    verify_origin(request, settings)
    header = request.headers.get("x-csrf-token")
    if not header or not tokens_match(header, csrf_hash):
        raise ApiError(
            403,
            "CSRF_INVALID",
            "Jeton CSRF absent ou invalide.",
        )
