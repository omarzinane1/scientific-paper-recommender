from fastapi import APIRouter, Request, Response, status

from app.api.deps import AuthDep, DbDep, SettingsDep
from app.core.errors import ApiError
from app.core.security import (
    clear_pre_auth_cookie,
    clear_session_cookie,
    new_token,
    require_csrf,
    require_pre_auth_csrf,
    set_pre_auth_cookie,
    set_session_cookie,
)
from app.repositories.sessions import SessionRepository
from app.schemas.auth import AuthOut, CsrfOut, LoginIn, RegisterIn, UserOut
from app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


def _session_cookie_max_age(settings) -> int:
    return settings.session_absolute_hours * 3600


def _complete_auth(
    response: Response,
    settings,
    user,
    raw_token: str,
    raw_csrf: str,
) -> AuthOut:
    set_session_cookie(
        response,
        settings,
        raw_token,
        max_age=_session_cookie_max_age(settings),
    )
    clear_pre_auth_cookie(response, settings)
    return AuthOut(user=UserOut.model_validate(user), csrf_token=raw_csrf)


@router.get("/csrf", response_model=CsrfOut)
def csrf(
    request: Request,
    response: Response,
    db: DbDep,
    settings: SettingsDep,
) -> CsrfOut:
    raw_token = request.cookies.get(settings.cookie_name)
    if raw_token:
        try:
            context = AuthService(db, settings).authenticate(raw_token)
        except ApiError as error:
            if error.status != 401:
                raise
            clear_session_cookie(response, settings)
        else:
            token = AuthService(db, settings).rotate_csrf(context)
            return CsrfOut(csrf_token=token)

    pre_auth_token = new_token()
    set_pre_auth_cookie(response, settings, pre_auth_token)
    return CsrfOut(csrf_token=pre_auth_token)


@router.post(
    "/register",
    response_model=AuthOut,
    status_code=status.HTTP_201_CREATED,
)
def register(
    payload: RegisterIn,
    request: Request,
    response: Response,
    db: DbDep,
    settings: SettingsDep,
) -> AuthOut:
    require_pre_auth_csrf(request, settings)
    old_token = request.cookies.get(settings.cookie_name)
    if old_token:
        SessionRepository(db).revoke_by_raw_token(old_token)

    service = AuthService(db, settings)
    user, _session, raw_token, raw_csrf = service.register(
        payload.display_name, payload.email, payload.password
    )
    return _complete_auth(response, settings, user, raw_token, raw_csrf)


@router.post("/login", response_model=AuthOut)
def login(
    payload: LoginIn,
    request: Request,
    response: Response,
    db: DbDep,
    settings: SettingsDep,
) -> AuthOut:
    require_pre_auth_csrf(request, settings)
    old_token = request.cookies.get(settings.cookie_name)
    if old_token:
        SessionRepository(db).revoke_by_raw_token(old_token)

    service = AuthService(db, settings)
    user, _session, raw_token, raw_csrf = service.login(payload.email, payload.password)
    return _complete_auth(response, settings, user, raw_token, raw_csrf)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    response: Response,
    db: DbDep,
    settings: SettingsDep,
    context: AuthDep,
) -> Response:
    require_csrf(request, settings, context.session.csrf_hash)
    AuthService(db, settings).logout(context)
    clear_session_cookie(response, settings)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
