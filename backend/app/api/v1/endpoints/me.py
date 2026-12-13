from fastapi import APIRouter, Request, Response, status

from app.api.deps import AuthDep, DbDep, SettingsDep
from app.core.security import clear_session_cookie, require_csrf
from app.schemas.auth import DeleteMeIn, PatchMeIn, UserOut
from app.services.auth import AuthService

router = APIRouter(prefix="/me", tags=["me"])


@router.get("", response_model=UserOut)
def read_me(context: AuthDep) -> UserOut:
    return UserOut.model_validate(context.user)


@router.patch("", response_model=UserOut)
def update_me(
    payload: PatchMeIn,
    request: Request,
    context: AuthDep,
    db: DbDep,
    settings: SettingsDep,
) -> UserOut:
    require_csrf(request, settings, context.session.csrf_hash)
    user = AuthService(db, settings).update_display_name(context, payload.display_name)
    return UserOut.model_validate(user)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def delete_me(
    payload: DeleteMeIn,
    request: Request,
    response: Response,
    context: AuthDep,
    db: DbDep,
    settings: SettingsDep,
) -> Response:
    require_csrf(request, settings, context.session.csrf_hash)
    AuthService(db, settings).delete_account(context, payload.password)
    clear_session_cookie(response, settings)
    return Response(status_code=status.HTTP_204_NO_CONTENT, headers=response.headers)
